import pytest

# 일반 API Client 확인
def test_client_fixture(client):
    response = client.get(
        "/v1/products/1001/stock"
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 10


# 비동기 API Client 확인
@pytest.mark.asyncio
async def test_async_client_fixture(async_client):
    response = await async_client.get(
        "/v1/products/1001/stock"
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 10

# 애플리케이션 생성 확인
def test_app_fixture(app):
    assert app.title == "kssongAPI"


# 재고 서비스 확인
def test_stock_service_fixture(stock_service):
    result = stock_service.get_stock("1001")

    assert result["stock"] == 10