from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Product, CartItem, Order, OrderItem


def checkout(
    db: Session,
    customer_id: str,
    idempotency_key: str | None = None,
):
    try:
        if idempotency_key:
            existing = db.scalar(
                select(Order).where(
                    Order.idempotency_key == idempotency_key
                )
            )

            if existing:
                if existing.customer_id != customer_id:
                    raise HTTPException(
                        status_code=409,
                        detail="Idempotency key belongs to another customer",
                    )
                return existing

        cart_items = db.scalars(
            select(CartItem)
            .where(CartItem.customer_id == customer_id)
            .order_by(CartItem.product_id)
        ).all()

        if not cart_items:
            raise HTTPException(status_code=400, detail="Cart is empty")

        product_ids = [item.product_id for item in cart_items]

        products = db.scalars(
            select(Product)
            .where(Product.id.in_(product_ids))
            .order_by(Product.id)
            .with_for_update()
        ).all()

        product_map = {product.id: product for product in products}

        total = Decimal("0.00")
        order_lines = []

        for cart_item in cart_items:
            product = product_map.get(cart_item.product_id)

            if not product or not product.active:
                raise HTTPException(
                    status_code=400,
                    detail=f"Product {cart_item.product_id} unavailable",
                )

            if product.stock < cart_item.quantity:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for {product.name}",
                )

            line_total = product.price * cart_item.quantity
            total += line_total

            order_lines.append(
                {
                    "product": product,
                    "quantity": cart_item.quantity,
                    "price": product.price,
                }
            )

        order = Order(
            customer_id=customer_id,
            status="CONFIRMED",
            total_amount=total,
            idempotency_key=idempotency_key,
        )

        db.add(order)
        db.flush()

        for line in order_lines:
            product = line["product"]

            db.add(
                OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    product_name=product.name,
                    quantity=line["quantity"],
                    unit_price=line["price"],
                )
            )

            product.stock -= line["quantity"]

        for cart_item in cart_items:
            db.delete(cart_item)

        db.commit()
        db.refresh(order)

        return order

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
