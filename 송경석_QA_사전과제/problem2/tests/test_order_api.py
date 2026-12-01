import pytest
from uuid import UUID


ORDER_URL = "/v1/orders"


# ORDER-001: 정상 주문 및 재고 차감
def test_create_order_success(client, stock_service):

    payload = {
        "productId": "1001",
        "customerId": "user1",
        "quantity": 2
    }

    response = client.post(ORDER_URL, json=payload)

    assert response.status_code == 200

    data = response.json()

    assert UUID(data["orderId"]).version == 4
    assert data["productId"] == "1001"
    assert data["customerId"] == "user1"
    assert data["quantity"] == 2
    assert data["status"] == "COMPLETED"
    assert data["remainingStock"] == 8

    # 재고 조회 API를 통한 정합성 검증
    stock_response = client.get(
        "/v1/products/1001/stock"
    )

    assert stock_response.status_code == 200
    assert stock_response.json()["stock"] == 8
    assert stock_response.json()["status"] == "IN_STOCK"

    # 내부 주문 데이터 검증
    assert len(stock_service.orders) == 1
    assert data["orderId"] in stock_service.orders


# ORDER-002 ~ 003: 정상 주문 경계값
@pytest.mark.parametrize(
    "quantity, expected_stock, expected_status",
    [
        pytest.param(
            1, 9, "IN_STOCK",
            id="ORDER-002-minimum-quantity"
        ),
        pytest.param(
            10, 0, "SOLD_OUT",
            id="ORDER-003-maximum-quantity"
        )
    ]
)
def test_create_order_boundary(
    client,
    quantity,
    expected_stock,
    expected_status
):

    payload = {
        "productId": "1001",
        "customerId": "user1",
        "quantity": quantity
    }

    response = client.post(ORDER_URL, json=payload)

    assert response.status_code == 200
    assert response.json()["quantity"] == quantity
    assert response.json()["status"] == "COMPLETED"
    assert response.json()["remainingStock"] == expected_stock

    stock_response = client.get(
        "/v1/products/1001/stock"
    )

    assert stock_response.status_code == 200
    assert stock_response.json()["stock"] == expected_stock
    assert stock_response.json()["status"] == expected_status


# ORDER-004 ~ 005: 재고 부족 주문
@pytest.mark.parametrize(
    "product_id, quantity, initial_stock",
    [
        pytest.param(
            "1001", 11, 10,
            id="ORDER-004-exceed-stock"
        ),
        pytest.param(
            "1003", 1, 0,
            id="ORDER-005-sold-out"
        )
    ]
)
def test_create_order_out_of_stock(
    client,
    stock_service,
    product_id,
    quantity,
    initial_stock
):

    payload = {
        "productId": product_id,
        "customerId": "user1",
        "quantity": quantity
    }

    response = client.post(ORDER_URL, json=payload)

    assert response.status_code == 409
    assert response.json()["detail"] == "OUT_OF_STOCK"

    # 실패한 주문으로 재고가 변경되지 않았는지 검증
    stock_response = client.get(
        f"/v1/products/{product_id}/stock"
    )

    assert stock_response.status_code == 200
    assert stock_response.json()["stock"] == initial_stock

    # 실패한 주문이 저장되지 않았는지 검증
    assert len(stock_service.orders) == 0


# ORDER-006: 미등록 상품 주문
def test_create_order_product_not_found(
    client,
    stock_service
):

    payload = {
        "productId": "9999",
        "customerId": "user1",
        "quantity": 1
    }

    response = client.post(ORDER_URL, json=payload)

    assert response.status_code == 404
    assert response.json()["detail"] == "PRODUCT_NOT_FOUND"
    assert len(stock_service.orders) == 0


# ORDER-007 ~ 009: 잘못된 주문 수량
@pytest.mark.parametrize(
    "quantity",
    [
        pytest.param(0, id="ORDER-007-zero"),
        pytest.param(-1, id="ORDER-008-negative"),
        pytest.param(1.5, id="ORDER-009-decimal")
    ]
)
def test_create_order_invalid_quantity(
    client,
    stock_service,
    quantity
):

    payload = {
        "productId": "1001",
        "customerId": "user1",
        "quantity": quantity
    }

    response = client.post(ORDER_URL, json=payload)

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "quantity"]
        for error in errors
    )

    stock_response = client.get(
        "/v1/products/1001/stock"
    )

    assert stock_response.status_code == 200
    assert stock_response.json()["stock"] == 10
    assert len(stock_service.orders) == 0


# ORDER-010: 필수 데이터 누락
def test_create_order_missing_customer_id(
    client,
    stock_service
):

    payload = {
        "productId": "1001",
        "quantity": 1
    }

    response = client.post(ORDER_URL, json=payload)

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "customerId"]
        for error in errors
    )

    stock_response = client.get(
        "/v1/products/1001/stock"
    )

    assert stock_response.status_code == 200
    assert stock_response.json()["stock"] == 10
    assert len(stock_service.orders) == 0
