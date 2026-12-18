from decimal import Decimal

from app.models import CartItem, Order, OrderItem, Product


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "NovaCart"
    assert response.json()["version"] == "1.0.0"
    assert response.json()["status"] == "running"


def test_liveness_endpoint(client):
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_readiness_endpoint(client):
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["database"] == "connected"
    assert response.json()["redis"] == "connected"


def test_products_endpoint(client, product):
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    body = response.json()

    assert body["source"] == "postgresql"
    assert len(body["products"]) == 1
    assert body["products"][0]["name"] == "Test NovaBook"


def test_add_to_cart(client, product):
    response = client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": product.id,
            "quantity": 2,
        },
    )

    assert response.status_code == 200
    assert response.json()["quantity"] == 2


def test_add_same_product_updates_quantity(client, product):
    payload = {
        "customer_id": "test-customer-001",
        "product_id": product.id,
        "quantity": 2,
    }

    first = client.post("/api/v1/cart/items", json=payload)
    second = client.post("/api/v1/cart/items", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["quantity"] == 4


def test_cart_rejects_unknown_product(client):
    response = client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": 99999,
            "quantity": 1,
        },
    )

    assert response.status_code == 404


def test_cart_rejects_insufficient_stock(client, product):
    response = client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": product.id,
            "quantity": 11,
        },
    )

    assert response.status_code == 409


def test_get_cart_total(client, product):
    client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": product.id,
            "quantity": 2,
        },
    )

    response = client.get("/api/v1/cart/test-customer-001")

    assert response.status_code == 200
    assert response.json()["total"] == "2000.00"
    assert response.json()["items"][0]["quantity"] == 2


def test_remove_cart_item(client, product):
    client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": product.id,
            "quantity": 1,
        },
    )

    response = client.delete(
        f"/api/v1/cart/test-customer-001/items/{product.id}"
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Cart item removed"


def test_remove_missing_cart_item_returns_404(client, product):
    response = client.delete(
        f"/api/v1/cart/test-customer-001/items/{product.id}"
    )

    assert response.status_code == 404


def test_checkout_rejects_empty_cart(client):
    response = client.post(
        "/api/v1/orders",
        json={"customer_id": "test-customer-001"},
    )

    assert response.status_code == 400


def test_successful_checkout(client, db_session, product):
    client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": product.id,
            "quantity": 2,
        },
    )

    response = client.post(
        "/api/v1/orders",
        json={"customer_id": "test-customer-001"},
        headers={"Idempotency-Key": "test-order-001"},
    )

    assert response.status_code == 200

    body = response.json()
    assert body["customer_id"] == "test-customer-001"
    assert body["status"] == "CONFIRMED"
    assert body["total_amount"] == "2000.00"

    db_session.refresh(product)
    assert product.stock == 8

    remaining_cart = db_session.query(CartItem).filter_by(
        customer_id="test-customer-001"
    ).count()
    assert remaining_cart == 0


def test_checkout_idempotency(client, db_session, product):
    client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": product.id,
            "quantity": 1,
        },
    )

    headers = {"Idempotency-Key": "duplicate-order-001"}
    payload = {"customer_id": "test-customer-001"}

    first = client.post(
        "/api/v1/orders", json=payload, headers=headers
    )
    second = client.post(
        "/api/v1/orders", json=payload, headers=headers
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["order_id"] == second.json()["order_id"]

    assert db_session.query(Order).count() == 1
    assert db_session.query(OrderItem).count() == 1

    db_session.refresh(product)
    assert product.stock == 9


def test_idempotency_key_cannot_be_reused_by_another_customer(
    client, product
):
    client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "customer-one",
            "product_id": product.id,
            "quantity": 1,
        },
    )

    first = client.post(
        "/api/v1/orders",
        json={"customer_id": "customer-one"},
        headers={"Idempotency-Key": "shared-key-001"},
    )

    second = client.post(
        "/api/v1/orders",
        json={"customer_id": "customer-two"},
        headers={"Idempotency-Key": "shared-key-001"},
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_order_retrieval(client, product):
    client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": product.id,
            "quantity": 1,
        },
    )

    created = client.post(
        "/api/v1/orders",
        json={"customer_id": "test-customer-001"},
    )

    order_id = created.json()["order_id"]
    response = client.get(f"/api/v1/orders/{order_id}")

    assert response.status_code == 200
    assert response.json()["order_id"] == order_id
    assert len(response.json()["items"]) == 1


def test_unknown_order_returns_404(client):
    response = client.get("/api/v1/orders/99999")

    assert response.status_code == 404


def test_invalid_idempotency_key_returns_400(client):
    response = client.post(
        "/api/v1/orders",
        json={"customer_id": "test-customer-001"},
        headers={"Idempotency-Key": "x" * 101},
    )

    assert response.status_code == 400


def test_inactive_product_is_not_available(client, db_session):
    inactive = Product(
        sku="TEST-INACTIVE",
        name="Inactive Product",
        description="Not for sale",
        price=Decimal("500.00"),
        stock=5,
        active=False,
    )
    db_session.add(inactive)
    db_session.commit()

    response = client.post(
        "/api/v1/cart/items",
        json={
            "customer_id": "test-customer-001",
            "product_id": inactive.id,
            "quantity": 1,
        },
    )

    assert response.status_code == 404
