import os
import time
import logging

import psycopg2
import redis

from fastapi import FastAPI
from pydantic import BaseModel


app = FastAPI(title="Enterprise E-Commerce API")

logging.basicConfig(
    filename="/app/logs/application.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

logger = logging.getLogger(__name__)

DB_HOST = os.getenv("DB_HOST", "db")
DB_NAME = os.getenv("POSTGRES_DB", "ecommerce")
DB_USER = os.getenv("POSTGRES_USER", "admin")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")

REDIS_HOST = os.getenv("REDIS_HOST", "cache")


def get_db():
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        connect_timeout=5
    )


def get_redis():
    return redis.Redis(
        host=REDIS_HOST,
        port=6379,
        decode_responses=True,
        socket_connect_timeout=3
    )


@app.on_event("startup")
def startup():
    for attempt in range(1, 16):
        try:
            connection = get_db()
            with connection:
                with connection.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS orders (
                            id SERIAL PRIMARY KEY,
                            customer VARCHAR(100) NOT NULL,
                            product VARCHAR(100) NOT NULL
                        )
                    """)
            connection.close()

            get_redis().ping()
            logger.info("Database and Redis connected")
            return

        except Exception as error:
            logger.warning("Startup attempt %s failed: %s", attempt, error)
            time.sleep(3)

    raise RuntimeError("Database or Redis unavailable")


class Order(BaseModel):
    customer: str
    product: str


@app.get("/api/health")
def health():
    db = get_db()
    db.close()

    get_redis().ping()

    return {
        "status": "healthy",
        "database": "connected",
        "redis": "connected"
    }


@app.get("/api/products")
def products():
    return [
        {"id": 1, "name": "Laptop", "price": 65000},
        {"id": 2, "name": "Mobile", "price": 25000},
        {"id": 3, "name": "Monitor", "price": 15000}
    ]


@app.post("/api/orders")
def create_order(order: Order):
    connection = get_db()

    with connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO orders (customer, product) VALUES (%s, %s) RETURNING id",
                (order.customer, order.product)
            )
            order_id = cursor.fetchone()[0]

    connection.close()

    logger.info("Order created: %s", order_id)

    return {"message": "Order created", "order_id": order_id}


@app.get("/api/orders")
def get_orders():
    connection = get_db()

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id, customer, product FROM orders ORDER BY id"
        )
        rows = cursor.fetchall()

    connection.close()

    return [
        {"id": row[0], "customer": row[1], "product": row[2]}
        for row in rows
    ]


@app.get("/api/cache/{key}")
def cache_demo(key: str):
    client = get_redis()

    value = client.get(key)

    if value:
        return {"source": "redis-cache", "value": value}

    client.setex(key, 300, f"Cached value for {key}")

    return {
        "source": "application",
        "value": f"Cached value for {key}"
    }