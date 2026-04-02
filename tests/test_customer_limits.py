from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from db.crud_utils import create_instance
from exceptions.custom_exceptions import CustomerLimitExceededError
from models.customer import Customer
from models.employee import Base, Employee
from services.customer_limits import (
    MAX_CUSTOMERS_PER_EMPLOYEE,
    ensure_employee_can_accept_customer,
)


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


async def _make_employee(db: AsyncSession, suffix: str) -> Employee:
    return await create_instance(
        Employee,
        {
            "firstname": "E",
            "lastname": suffix,
            "email": f"emp_{suffix}@example.com",
            "age": 30,
            "password": "hashed",
        },
        db,
    )


@pytest.mark.asyncio
async def test_ensure_accepts_up_to_max_customers_happy_path(
    db_session: AsyncSession,
) -> None:
    emp = await _make_employee(db_session, "one")
    for i in range(MAX_CUSTOMERS_PER_EMPLOYEE):
        await ensure_employee_can_accept_customer(db_session, emp.id)
        await create_instance(
            Customer,
            {
                "employee_id": emp.id,
                "firstname": "C",
                "lastname": str(i),
                "email": f"cust{i}@example.com",
            },
            db_session,
        )


@pytest.mark.asyncio
async def test_seventh_customer_rejected_with_clear_error(
    db_session: AsyncSession,
) -> None:
    emp = await _make_employee(db_session, "full")
    for i in range(MAX_CUSTOMERS_PER_EMPLOYEE):
        await create_instance(
            Customer,
            {
                "employee_id": emp.id,
                "firstname": "C",
                "lastname": str(i),
                "email": f"full{i}@example.com",
            },
            db_session,
        )

    with pytest.raises(CustomerLimitExceededError) as excinfo:
        await ensure_employee_can_accept_customer(db_session, emp.id)

    msg = str(excinfo.value.message)
    assert str(emp.id) in msg
    assert "6" in msg or "maximum" in msg.lower()


@pytest.mark.asyncio
async def test_different_employees_have_independent_limits(
    db_session: AsyncSession,
) -> None:
    e1 = await _make_employee(db_session, "a")
    e2 = await _make_employee(db_session, "b")
    for i in range(MAX_CUSTOMERS_PER_EMPLOYEE):
        await create_instance(
            Customer,
            {
                "employee_id": e1.id,
                "firstname": "C",
                "lastname": str(i),
                "email": f"e1_{i}@example.com",
            },
            db_session,
        )
    await ensure_employee_can_accept_customer(db_session, e2.id)
