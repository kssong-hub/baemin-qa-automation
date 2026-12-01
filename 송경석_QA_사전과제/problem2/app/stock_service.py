from threading import Lock
from uuid import uuid4

from app.models import OrderRequest


# 비즈니스 로직 오류 정의
class StockServiceError(Exception):

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


# 재고 및 주문 관리 서비스
class StockService:

    # 생성자 및 초기 데이터 설정
    # 우유는 첨에 API 재고 조회 및 취소 확인용
    # 계란 재고 1개 셋팅해서 병렬 요청 진행해볼것..
    def __init__(self):

        self.products = {
            "1001": {"name": "우유", "stock": 10},
            "1002": {"name": "계란", "stock": 1},
            "1003": {"name": "생수", "stock": 0}
        }

        self.orders = {}

        self.stock_lock = Lock()


    # 1. 상품 재고 조회
    def get_stock(self, product_id: str):

        with self.stock_lock:

            if product_id not in self.products:
                raise StockServiceError("PRODUCT_NOT_FOUND")

            product = self.products[product_id]
            stock = product["stock"]

            status = "IN_STOCK" if stock > 0 else "SOLD_OUT"

            return {
                "productId": product_id,
                "productName": product["name"],
                "stock": stock,
                "status": status
            }


    # 2. 상품 주문 및 재고 차감
    def create_order(self, request: OrderRequest):

        with self.stock_lock:

            if request.productId not in self.products:
                raise StockServiceError("PRODUCT_NOT_FOUND")

            product = self.products[request.productId]

            if product["stock"] < request.quantity:
                raise StockServiceError("OUT_OF_STOCK")

            order_id = str(uuid4())

            product["stock"] -= request.quantity

            order = {
                "orderId": order_id,
                "productId": request.productId,
                "customerId": request.customerId,
                "quantity": request.quantity,
                "status": "COMPLETED"
            }

            self.orders[order_id] = order

            return {
                **order,
                "remainingStock": product["stock"]
            }


    # 3. 주문 취소 및 재고 복구
    def cancel_order(self, order_id: str):

        with self.stock_lock:

            if order_id not in self.orders:
                raise StockServiceError("ORDER_NOT_FOUND")

            order = self.orders[order_id]

            if order["status"] == "CANCELLED":
                raise StockServiceError("ORDER_ALREADY_CANCELLED")

            product = self.products[order["productId"]]

            product["stock"] += order["quantity"]

            order["status"] = "CANCELLED"

            return {
                **order,
                "remainingStock": product["stock"]
            }
