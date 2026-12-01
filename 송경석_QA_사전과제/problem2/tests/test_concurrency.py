
import asyncio
import pytest


ORDER_URL = "/v1/orders"


# 동시 요청 시작 제어 함수
async def run_concurrent_requests(request_factories):

    start_event = asyncio.Event()

    async def worker(request_factory):
        await start_event.wait()
        return await request_factory()

    tasks = [
        asyncio.create_task(worker(factory))
        for factory in request_factories
    ]

    # 각 Task가 실행될 기회를 제공
    await asyncio.sleep(0)

    # 대기 중인 요청을 함께 시작
    start_event.set()

    return await asyncio.wait_for(
        asyncio.gather(*tasks),
        timeout=10
    )


# CON-001: 마지막 재고 1개 동시 주문
@pytest.mark.asyncio
async def test_concurrent_last_stock_order(
    async_client,
    stock_service
):

    product_id = "1002"

    # Arrange: 초기 재고 확인
    before = await async_client.get(
        f"/v1/products/{product_id}/stock"
    )

    assert before.status_code == 200
    assert before.json()["stock"] == 1

    customer_a = {
        "productId": product_id,
        "customerId": "user1",
        "quantity": 1
    }

    customer_b = {
        "productId": product_id,
        "customerId": "user2",
        "quantity": 1
    }

    # Act: 두 고객의 동시 주문
    responses = await run_concurrent_requests([
        lambda: async_client.post(
            ORDER_URL, json=customer_a
        ),
        lambda: async_client.post(
            ORDER_URL, json=customer_b
        )
    ])

    # Assert: 성공 및 실패 건수 검증
    status_codes = sorted(
        response.status_code
        for response in responses
    )

    assert status_codes == [200, 409]

    success = next(
        response for response in responses
        if response.status_code == 200
    )

    failure = next(
        response for response in responses
        if response.status_code == 409
    )

    assert success.json()["status"] == "COMPLETED"
    assert success.json()["remainingStock"] == 0
    assert failure.json()["detail"] == "OUT_OF_STOCK"

    # 최종 재고 검증
    after = await async_client.get(
        f"/v1/products/{product_id}/stock"
    )

    assert after.status_code == 200
    assert after.json()["stock"] == 0
    assert after.json()["status"] == "SOLD_OUT"

    # 실제 주문 생성 건수 검증
    assert len(stock_service.orders) == 1

    order_id = success.json()["orderId"]

    assert order_id in stock_service.orders
    assert stock_service.orders[order_id]["quantity"] == 1
    assert stock_service.orders[order_id]["status"] == "COMPLETED"


# CON-002: 다수 고객 동시 주문
@pytest.mark.asyncio
async def test_concurrent_multiple_orders(
    async_client,
    stock_service
):

    product_id = "1001"
    initial_stock = 10
    customer_count = 20

    before = await async_client.get(
        f"/v1/products/{product_id}/stock"
    )

    assert before.status_code == 200
    assert before.json()["stock"] == initial_stock

    async def create_order(customer_id):

        payload = {
            "productId": product_id,
            "customerId": customer_id,
            "quantity": 1
        }

        return await async_client.post(
            ORDER_URL,
            json=payload
        )

    # 고객 20명의 동시 주문 요청
    responses = await run_concurrent_requests([
        lambda i=i: create_order(f"user{i}")
        for i in range(1, customer_count + 1)
    ])

    success_responses = [
        response for response in responses
        if response.status_code == 200
    ]

    failure_responses = [
        response for response in responses
        if response.status_code == 409
    ]

    assert len(responses) == customer_count
    assert len(success_responses) == initial_stock
    assert len(failure_responses) == (
        customer_count - initial_stock
    )

    # 성공 응답 데이터 검증
    order_ids = set()

    for response in success_responses:
        data = response.json()

        assert data["status"] == "COMPLETED"
        assert data["quantity"] == 1
        assert data["remainingStock"] >= 0

        order_ids.add(data["orderId"])

    assert len(order_ids) == initial_stock

    # 실패 응답 데이터 검증
    for response in failure_responses:
        assert response.json()["detail"] == "OUT_OF_STOCK"

    # 최종 재고 검증
    after = await async_client.get(
        f"/v1/products/{product_id}/stock"
    )

    assert after.status_code == 200
    assert after.json()["stock"] == 0
    assert after.json()["status"] == "SOLD_OUT"

    # 실제 주문 데이터 검증
    assert len(stock_service.orders) == initial_stock
    assert set(stock_service.orders) == order_ids

    total_ordered_quantity = sum(
        order["quantity"]
        for order in stock_service.orders.values()
        if order["status"] == "COMPLETED"
    )

    # 재고 정합성 검증
    assert (
        after.json()["stock"] + total_ordered_quantity
        == initial_stock
    )


# CON-003: 동일 주문 동시 취소
@pytest.mark.asyncio
async def test_concurrent_cancel_same_order(
    async_client,
    stock_service
):

    # Arrange: 주문 생성
    payload = {
        "productId": "1001",
        "customerId": "user1",
        "quantity": 2
    }

    order_response = await async_client.post(
        ORDER_URL,
        json=payload
    )

    assert order_response.status_code == 200
    assert order_response.json()["remainingStock"] == 8

    order_id = order_response.json()["orderId"]

    cancel_url = f"{ORDER_URL}/{order_id}/cancel"

    # Act: 동일 주문에 대한 동시 취소
    responses = await run_concurrent_requests([
        lambda: async_client.post(cancel_url),
        lambda: async_client.post(cancel_url)
    ])

    # Assert: 성공 1건, 실패 1건
    status_codes = sorted(
        response.status_code
        for response in responses
    )

    assert status_codes == [200, 409]

    success = next(
        response for response in responses
        if response.status_code == 200
    )

    failure = next(
        response for response in responses
        if response.status_code == 409
    )

    assert success.json()["status"] == "CANCELLED"
    assert success.json()["remainingStock"] == 10

    assert (
        failure.json()["detail"]
        == "ORDER_ALREADY_CANCELLED"
    )

    # 재고가 중복 복구되지 않았는지 검증
    stock_response = await async_client.get(
        "/v1/products/1001/stock"
    )

    assert stock_response.status_code == 200
    assert stock_response.json()["stock"] == 10
    assert stock_response.json()["status"] == "IN_STOCK"

    assert len(stock_service.orders) == 1
    assert stock_service.orders[order_id]["status"] == "CANCELLED"
