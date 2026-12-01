
# STOCK-001: 정상 재고 조회
def test_get_stock_success(client):
    response = client.get(
        "/v1/products/1001/stock"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["productId"] == "1001"
    assert data["productName"] == "우유"
    assert data["stock"] == 10
    assert data["status"] == "IN_STOCK"


# STOCK-002: 품절 상품 조회
def test_get_stock_sold_out(client):
    response = client.get(
        "/v1/products/1003/stock"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["productId"] == "1003"
    assert data["productName"] == "생수"
    assert data["stock"] == 0
    assert data["status"] == "SOLD_OUT"


# STOCK-003: 미등록 상품 조회
def test_get_stock_not_found(client):
    response = client.get(
        "/v1/products/9999/stock"
    )

    assert response.status_code == 404

    data = response.json()

    assert data["detail"] == "PRODUCT_NOT_FOUND"
