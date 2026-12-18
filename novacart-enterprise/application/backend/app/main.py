import json
from contextlib import asynccontextmanager
from decimal import Decimal

import redis
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database import Base, engine, get_db, SessionLocal
from app.models import Product, CartItem, Order, OrderItem
from app.schemas import CartRequest, CheckoutRequest
from app.services.order_service import checkout


cache = redis.Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=3,
    socket_timeout=3,
)


def seed_products():
    with SessionLocal() as db:
        if db.scalar(select(Product.id).limit(1)) is not None:
            return

        products = [
            Product(
                sku="NC-LAP-001",
                name="NovaBook Pro Laptop",
                description="Professional laptop with 16GB RAM and 512GB SSD",
                price=Decimal("74999.00"),
                stock=20,
            ),
            Product(
                sku="NC-PHN-002",
                name="NovaPhone X",
                description="Premium smartphone with 256GB storage",
                price=Decimal("42999.00"),
                stock=35,
            ),
            Product(
                sku="NC-HDP-003",
                name="NovaSound Headphones",
                description="Wireless noise-cancelling headphones",
                price=Decimal("4999.00"),
                stock=50,
            ),
            Product(
                sku="NC-MON-004",
                name="NovaView Monitor",
                description="27-inch QHD professional monitor",
                price=Decimal("18999.00"),
                stock=15,
            ),
        ]

        db.add_all(products)
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    cache.ping()
    seed_products()
    yield
    cache.close()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="NovaCart Enterprise E-Commerce API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "status": "running",
    }


@app.get("/health/live")
def liveness():
    return {"status": "alive"}


@app.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        cache.ping()
        return {
            "status": "ready",
            "database": "connected",
            "redis": "connected",
        }
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Application dependencies unavailable",
        )


@app.get("/api/v1/products")
def get_products(db: Session = Depends(get_db)):
    cache_key = "novacart:products:v1"

    try:
        cached = cache.get(cache_key)
        if cached:
            return {
                "source": "redis-cache",
                "products": json.loads(cached),
            }
    except redis.RedisError:
        pass

    products = db.scalars(
        select(Product).where(Product.active.is_(True)).order_by(Product.id)
    ).all()

    result = [
        {
            "id": product.id,
            "sku": product.sku,
            "name": product.name,
            "description": product.description,
            "price": str(product.price),
            "stock": product.stock,
        }
        for product in products
    ]

    try:
        cache.setex(
            cache_key,
            settings.CACHE_TTL,
            json.dumps(result),
        )
    except redis.RedisError:
        pass

    return {"source": "postgresql", "products": result}


@app.post("/api/v1/cart/items")
def add_to_cart(
    request: CartRequest,
    db: Session = Depends(get_db),
):
    product = db.get(Product, request.product_id)

    if not product or not product.active:
        raise HTTPException(status_code=404, detail="Product not found")

    if product.stock < request.quantity:
        raise HTTPException(status_code=409, detail="Insufficient inventory")

    item = db.scalar(
        select(CartItem).where(
            CartItem.customer_id == request.customer_id,
            CartItem.product_id == request.product_id,
        )
    )

    new_quantity = request.quantity + (item.quantity if item else 0)

    if new_quantity > product.stock:
        raise HTTPException(status_code=409, detail="Quantity exceeds stock")

    if item:
        item.quantity = new_quantity
    else:
        item = CartItem(
            customer_id=request.customer_id,
            product_id=request.product_id,
            quantity=request.quantity,
        )
        db.add(item)

    db.commit()

    return {
        "message": "Cart updated",
        "customer_id": request.customer_id,
        "product_id": request.product_id,
        "quantity": new_quantity,
    }


@app.get("/api/v1/cart/{customer_id}")
def get_cart(customer_id: str, db: Session = Depends(get_db)):
    rows = db.execute(
        select(CartItem, Product)
        .join(Product, Product.id == CartItem.product_id)
        .where(CartItem.customer_id == customer_id)
    ).all()

    items = []
    total = Decimal("0.00")

    for cart_item, product in rows:
        line_total = product.price * cart_item.quantity
        total += line_total

        items.append(
            {
                "product_id": product.id,
                "name": product.name,
                "unit_price": str(product.price),
                "quantity": cart_item.quantity,
                "line_total": str(line_total),
            }
        )

    return {
        "customer_id": customer_id,
        "items": items,
        "total": str(total),
    }


@app.delete("/api/v1/cart/{customer_id}/items/{product_id}")
def remove_cart_item(
    customer_id: str,
    product_id: int,
    db: Session = Depends(get_db),
):
    item = db.scalar(
        select(CartItem).where(
            CartItem.customer_id == customer_id,
            CartItem.product_id == product_id,
        )
    )

    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    db.delete(item)
    db.commit()

    return {"message": "Cart item removed"}


@app.post("/api/v1/orders")
def create_order(
    request: CheckoutRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    if idempotency_key and len(idempotency_key) > 100:
        raise HTTPException(status_code=400, detail="Invalid idempotency key")

    order = checkout(
        db=db,
        customer_id=request.customer_id,
        idempotency_key=idempotency_key,
    )

    return {
        "order_id": order.id,
        "customer_id": order.customer_id,
        "status": order.status,
        "total_amount": str(order.total_amount),
        "created_at": order.created_at.isoformat(),
    }


@app.get("/api/v1/orders/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.get(Order, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    items = db.scalars(
        select(OrderItem).where(OrderItem.order_id == order_id)
    ).all()

    return {
        "order_id": order.id,
        "customer_id": order.customer_id,
        "status": order.status,
        "total_amount": str(order.total_amount),
        "items": [
            {
                "product_id": item.product_id,
                "product_name": item.product_name,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price),
            }
            for item in items
        ],
    }
