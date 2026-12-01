ORDER_URL = "/v1/orders"


# 공통 주문 생성 함수
def create_test_order(
    client,
    product_id="1001",
    customer_id="user1",
    quantity=2
):
    payload = {
        "productId": product_id,
        "customerId": customer_id,
        "quantity": quantity
    }

    response = client.post(
        ORDER_URL,
        json=payload
    )

    assert response.status_code == 200, response.text

    return response.json()


# CANCEL-001: 정상 주문 취소
def test_cancel_order_success(client, stock_service):

    order = create_test_order(client)
    order_id = order["orderId"]

    response = client.post(
        f"{ORDER_URL}/{order_id}/cancel"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["orderId"] == order_id
    assert data["productId"] == "1001"
    assert data["customerId"] == "user1"
    assert data["quantity"] == 2
    assert data["status"] == "CANCELLED"
    assert data["remainingStock"] == 10

    assert stock_service.orders[order_id]["status"] == "CANCELLED"


# CANCEL-002: 취소 후 재고 복구
def test_cancel_order_restore_stock(client):

    order = create_test_order(client)

    before = client.get(
        "/v1/products/1001/stock"
    )

    assert before.status_code == 200
    assert before.json()["stock"] == 8

    response = client.post(
        f"{ORDER_URL}/{order['orderId']}/cancel"
    )

    assert response.status_code == 200

    after = client.get(
        "/v1/products/1001/stock"
    )

    assert after.status_code == 200
    assert after.json()["stock"] == 10
    assert after.json()["status"] == "IN_STOCK"


# CANCEL-003: 동일 주문 중복 취소
def test_cancel_order_already_cancelled(
    client,
    stock_service
):

    order = create_test_order(client)
    order_id = order["orderId"]

    first = client.post(
        f"{ORDER_URL}/{order_id}/cancel"
    )

    assert first.status_code == 200

    second = client.post(
        f"{ORDER_URL}/{order_id}/cancel"
    )

    assert second.status_code == 409
    assert second.json()["detail"] == "ORDER_ALREADY_CANCELLED"

    # 중복 취소로 재고가 증가하지 않는지 검증
    stock = client.get(
        "/v1/products/1001/stock"
    )

    assert stock.status_code == 200
    assert stock.json()["stock"] == 10

    assert len(stock_service.orders) == 1
    assert stock_service.orders[order_id]["status"] == "CANCELLED"


# CANCEL-004: 미등록 주문 취소
def test_cancel_order_not_found(
    client,
    stock_service
):

    response = client.post(
        f"{ORDER_URL}/unknown-order-id/cancel"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "ORDER_NOT_FOUND"

    stock = client.get(
        "/v1/products/1001/stock"
    )

    assert stock.status_code == 200
    assert stock.json()["stock"] == 10
    assert len(stock_service.orders) == 0


# CANCEL-005: 품절 상품 주문 취소
def test_cancel_order_restore_sold_out_product(client):

    order = create_test_order(
        client,
        product_id="1002",
        quantity=1
    )

    before = client.get(
        "/v1/products/1002/stock"
    )

    assert before.status_code == 200
    assert before.json()["stock"] == 0
    assert before.json()["status"] == "SOLD_OUT"

    response = client.post(
        f"{ORDER_URL}/{order['orderId']}/cancel"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    assert response.json()["remainingStock"] == 1

    after = client.get(
        "/v1/products/1002/stock"
    )

    assert after.status_code == 200
    assert after.json()["stock"] == 1
    assert after.json()["status"] == "IN_STOCK"


# CANCEL-006: 여러 주문 중 특정 주문만 취소
def test_cancel_order_independent(
    client,
    stock_service
):

    order_a = create_test_order(
        client,
        customer_id="user1",
        quantity=2
    )

    order_b = create_test_order(
        client,
        customer_id="user2",
        quantity=3
    )

    before = client.get(
        "/v1/products/1001/stock"
    )

    assert before.status_code == 200
    assert before.json()["stock"] == 5

    response = client.post(
        f"{ORDER_URL}/{order_a['orderId']}/cancel"
    )

    assert response.status_code == 200
    assert response.json()["remainingStock"] == 7

    after = client.get(
        "/v1/products/1001/stock"
    )

    assert after.status_code == 200
    assert after.json()["stock"] == 7

    assert len(stock_service.orders) == 2

    assert stock_service.orders[
        order_a["orderId"]
    ]["status"] == "CANCELLED"

    assert stock_service.orders[
        order_b["orderId"]
    ]["status"] == "COMPLETED"
