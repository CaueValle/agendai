import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.database import get_async_session
from app.main import app
from app.models import Base

engine = create_async_engine(settings.test_database_url, poolclass=NullPool)
TestSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
async def session():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session


@pytest.fixture
async def client(session):
    async def override_get_async_session():
        yield session

    app.dependency_overrides[get_async_session] = override_get_async_session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    async def make(email: str = "ze@email.com") -> dict[str, str]:
        password = "senha12345"
        await client.post(
            "/auth/register", json={"name": "Ze", "email": email, "password": password}
        )
        response = await client.post(
            "/auth/login", data={"username": email, "password": password}
        )
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return make


@pytest.fixture
async def create_business(client):
    async def make(headers: dict[str, str], name: str = "Test Business") -> dict:
        response = await client.post(
            "/businesses",
            json={"name": name, "timezone": "America/Sao_Paulo"},
            headers=headers,
        )

        assert response.status_code == 201
        return response.json()

    return make


@pytest.fixture
async def create_service(client):
    async def make(
        business_id: int, headers: dict[str, str], name: str = "Test Service"
    ) -> dict:
        response = await client.post(
            f"/businesses/{business_id}/services",
            json={"name": name, "duration_minutes": 30, "price_amount": "40.00"},
            headers=headers,
        )

        assert response.status_code == 201
        return response.json()

    return make


@pytest.fixture
async def create_professional(client):
    async def make(
        business_id: int,
        headers: dict[str, str],
        name: str = "Teste",
        bio: str | None = "Test Bio",
    ) -> dict:
        response = await client.post(
            f"/businesses/{business_id}/professionals",
            json={"name": name, "bio": bio},
            headers=headers,
        )

        assert response.status_code == 201
        return response.json()

    return make


@pytest.fixture
async def create_working_hour(client):
    async def make(
        business_id: int,
        professional_id: int,
        headers: dict[str, str],
        weekday: int = 0,
        start_time: str = "09:00",
        end_time: str = "12:00",
    ) -> dict:
        response = await client.post(
            f"/businesses/{business_id}/professionals/{professional_id}/working-hours",
            json={"weekday": weekday, "start_time": start_time, "end_time": end_time},
            headers=headers,
        )

        assert response.status_code == 201
        return response.json()

    return make


@pytest.fixture
def create_time_off(client):
    async def make(
        business_id: int,
        professional_id: int,
        headers: dict[str, str],
        start_time: str = "2026-12-16T09:00:00-03:00",
        end_time: str = "2026-12-18T18:00:00-03:00",
        reason: str = "Atestado médico",
    ) -> dict:
        response = await client.post(
            f"/businesses/{business_id}/professionals/{professional_id}/time-off",
            json={"start_time": start_time, "end_time": end_time, "reason": reason},
            headers=headers,
        )
        assert response.status_code == 201
        return response.json()

    return make


@pytest.fixture
def create_professional_service(client):
    async def make(
        business_id: int, professional_id: int, service_id: int, headers: dict[str, str]
    ) -> dict:
        response = await client.post(
            f"/businesses/{business_id}/professionals/{professional_id}/services",
            json={"service_id": service_id},
            headers=headers,
        )

        assert response.status_code == 201
        return response.json()

    return make


@pytest.fixture
async def structure(
    auth_headers,
    create_business,
    create_professional,
    create_service,
    create_working_hour,
    create_professional_service,
):
    owner = await auth_headers()
    user = await auth_headers("user@example.com")
    business = await create_business(owner)
    professional = await create_professional(business["id"], owner)
    service = await create_service(business["id"], owner)
    await create_working_hour(business["id"], professional["id"], owner)
    await create_professional_service(
        business["id"], professional["id"], service["id"], owner
    )

    return {
        "owner": owner,
        "user": user,
        "business": business,
        "professional": professional,
        "service": service,
    }
