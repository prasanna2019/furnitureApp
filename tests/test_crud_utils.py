from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from db.crud_utils import create_instance, get_by_id, update_instance
from exceptions.custom_exceptions import ConflictError, ResourceNotFoundError
from models.employee import Base, Employee


@pytest.fixture
async def db_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine, expire_on_commit=False, class_=AsyncSession
    )
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_create_and_update_employee_happy_path(db_session: AsyncSession) -> None:
    created = await create_instance(
        Employee,
        {
            "firstname": "Jane",
            "lastname": "Doe",
            "email": "jane@example.com",
            "age": 27,
            "password": "hashed-secret",
        },
        db_session,
    )
    updated = await update_instance(
        created, {"firstname": "Janet", "password": "hashed-secret-2"}, db_session
    )

    assert created.id is not None
    assert updated.firstname == "Janet"


@pytest.mark.asyncio
async def test_get_by_id_raises_not_found(db_session: AsyncSession) -> None:
    with pytest.raises(ResourceNotFoundError):
        await get_by_id(Employee, 999, db_session)


@pytest.mark.asyncio
async def test_create_employee_duplicate_email_raises_conflict(
    db_session: AsyncSession,
) -> None:
    payload = {
        "firstname": "Alex",
        "lastname": "Smith",
        "email": "alex@example.com",
        "age": 31,
        "password": "hashed-secret",
    }
    await create_instance(Employee, payload, db_session)

    with pytest.raises(ConflictError):
        await create_instance(Employee, payload, db_session)
