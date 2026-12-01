
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.models import (
    OrderRequest,
    StockResponse,
    OrderResponse,
    ErrorResponse
)

from app.stock_service import (
    StockService,
    StockServiceError
)


# 비즈니스 오류와 HTTP 상태 코드 매핑
ERROR_STATUS_CODES = {
    "PRODUCT_NOT_FOUND": 404,
    "ORDER_NOT_FOUND": 404,
    "OUT_OF_STOCK": 409,
    "ORDER_ALREADY_CANCELLED": 409
}


# FastAPI 애플리케이션 생성 함수
def create_app() -> FastAPI:

    app = FastAPI(
        title="kssongAPI",
        description="B마트 재고 테스트 자동화를 위한 Mock API",
        version="1.0.0"
    )

    # 독립적인 서비스 객체 생성
    service = StockService()

    # 애플리케이션 상태에 서비스 객체 저장
    app.state.service = service


    # 공통 비즈니스 오류 처리
    @app.exception_handler(StockServiceError)
    async def handle_service_error(
        request: Request,
        exc: StockServiceError
    ):
        status_code = ERROR_STATUS_CODES.get(exc.code, 500)

        return JSONResponse(
            status_code=status_code,
            content={"detail": exc.code}
        )


    # 1. 상품 재고 조회 API
    @app.get(
        "/v1/products/{productId}/stock",
        response_model=StockResponse,
        responses={
            404: {
                "model": ErrorResponse,
                "description": "상품을 찾을 수 없음"
            }
        }
    )
    def get_stock(productId: str):

        return service.get_stock(productId)


    # 2. 상품 주문 및 재고 차감 API
    @app.post(
        "/v1/orders",
        response_model=OrderResponse,
        responses={
            404: {
                "model": ErrorResponse,
                "description": "상품을 찾을 수 없음"
            },
            409: {
                "model": ErrorResponse,
                "description": "재고 부족"
            }
        }
    )
    def create_order(request: OrderRequest):

        return service.create_order(request)


    # 3. 주문 취소 및 재고 복구 API
    @app.post(
        "/v1/orders/{orderId}/cancel",
        response_model=OrderResponse,
        responses={
            404: {
                "model": ErrorResponse,
                "description": "주문을 찾을 수 없음"
            },
            409: {
                "model": ErrorResponse,
                "description": "이미 취소된 주문"
            }
        }
    )
    def cancel_order(orderId: str):

        return service.cancel_order(orderId)


    return app


# 서버 실행용 애플리케이션 객체
app = create_app()
