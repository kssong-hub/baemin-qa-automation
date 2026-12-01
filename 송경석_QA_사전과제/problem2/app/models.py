#라이브러리 불러오기 
#BaseModel(데이터 모델 정의 및 검증)
#Field(데이터 입력 조건 설정)
#Literal(허용되는 특정 값 제한)
from pydantic import BaseModel, Field
from typing import Literal


# 주문 요청 데이터 모델
class OrderRequest(BaseModel):
    productId: str
    customerId: str
    quantity: int = Field(ge=1, strict=True)


# 재고 조회 응답 데이터 모델
class StockResponse(BaseModel):
    productId: str
    productName: str
    stock: int = Field(ge=0)
    status: Literal["IN_STOCK", "SOLD_OUT"]


# 주문 및 주문 취소 응답 데이터 모델
class OrderResponse(BaseModel):
    orderId: str
    productId: str
    customerId: str
    quantity: int = Field(ge=1)
    status: Literal["COMPLETED", "CANCELLED"]
    remainingStock: int = Field(ge=0)


# 오류 응답 데이터 모델
class ErrorResponse(BaseModel):
    detail: str