import asyncio
from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.cache import cache
from app.core.database import Base, get_db
from app.core.security import get_password_hash
from app.main import app
from app.models.enums import OrganizationRole
from app.repositories.organization import OrganizationRepository
from app.repositories.user import UserRepository

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


class FakeRedisCache:

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def connect(self) -> None:
        pass

    async def disconnect(self) -> None:
        pass

    async def close(self) -> None:
        pass

    async def get(self, key: str) -> Any | None:
        return self._data.get(key)

    async def set(self, key: str, value: Any, ex: int | None = None) -> None:
        self._data[key] = value

    async def delete(self, key: str) -> None:
        self._data.pop(key, None)

    async def flushdb(self) -> None:
        self._data.clear()

    async def exists(self, key: str) -> bool:
        return key in self._data


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_engine() -> AsyncGenerator[Any, None]:
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_session(test_engine: Any) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield test_session

    app.dependency_overrides[get_db] = override_get_db

    fake_cache = FakeRedisCache()
    original_redis = cache._redis
    cache._redis = fake_cache

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    cache._redis = original_redis
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(test_session: AsyncSession) -> dict[str, Any]:
    user_repo = UserRepository(test_session)
    user = await user_repo.create(
        email="test@example.com",
        hashed_password=get_password_hash("testpassword"),
        name="Test User",
    )
    await test_session.commit()
    return {"id": user.id, "email": user.email, "password": "testpassword"}


@pytest_asyncio.fixture
async def test_organization(
    test_session: AsyncSession, test_user: dict[str, Any]
) -> dict[str, Any]:
    org_repo = OrganizationRepository(test_session)
    org = await org_repo.create(name="Test Organization")

    await org_repo.add_member(
        organization_id=org.id,
        user_id=test_user["id"],
        role=OrganizationRole.OWNER,
    )

    await test_session.commit()
    return {"id": org.id, "name": org.name}


@pytest_asyncio.fixture
async def auth_headers(
    client: AsyncClient, test_user: dict[str, Any]
) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": test_user["password"]},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
