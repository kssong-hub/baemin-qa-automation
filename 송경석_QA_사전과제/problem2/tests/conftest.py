# pytest	테스트 실행 및 Fixture 관리
# pytest_asyncio	비동기 테스트 및 비동기 Fixture 지원
# FastAPI	애플리케이션 타입 명시
# TestClient	동기 방식 HTTP 요청
# AsyncClient	비동기 방식 HTTP 요청
# ASGITransport	네트워크 연결 없이 ASGI 앱에 HTTP 요청 전달

import pytest
import pytest_asyncio

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

from app.main import create_app
from app.stock_service import StockService

# 공통 , 테스트 환경, 사전 조건 등을 관리
# 1. 테스트 전용 FastAPI 애플리케이션
@pytest.fixture(scope="function")
def app() -> FastAPI:
    """테스트마다 독립적인 애플리케이션을 생성한다."""

    return create_app()


# 2. 재고 서비스 객체
@pytest.fixture(scope="function")
def stock_service(app: FastAPI) -> StockService:
    """재고 및 주문 데이터 검증을 위한 서비스 객체를 반환한다."""

    return app.state.service


# 3. 일반 API 테스트용 Client
@pytest.fixture(scope="function")
def client(app: FastAPI):
    """동기 방식의 API 테스트 Client를 생성한다."""

    with TestClient(app) as test_client:
        yield test_client


# 4. 동시성 테스트용 비동기 Client
@pytest_asyncio.fixture(scope="function")
async def async_client(app: FastAPI):
    """비동기 API 요청을 위한 Client를 생성한다."""

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver"
    ) as test_client:
        yield test_client