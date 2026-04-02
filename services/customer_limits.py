"""Business rules for how many customers an employee may manage."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.custom_exceptions import CustomerLimitExceededError
from logging_config import get_logger
from models.customer import Customer

logger = get_logger(__name__)

MAX_CUSTOMERS_PER_EMPLOYEE = 6


async def count_customers_for_employee(db: AsyncSession, employee_id: int) -> int:
    stmt = select(func.count()).select_from(Customer).where(
        Customer.employee_id == employee_id
    )
    result = await db.execute(stmt)
    return int(result.scalar_one())


async def ensure_employee_can_accept_customer(
    db: AsyncSession, employee_id: int
) -> None:
    """Raise if the employee already has the maximum number of customers."""
    n = await count_customers_for_employee(db, employee_id)
    if n >= MAX_CUSTOMERS_PER_EMPLOYEE:
        logger.warning(
            "employee_customer_limit_exceeded",
            employee_id=employee_id,
            current_customer_count=n,
            max_allowed=MAX_CUSTOMERS_PER_EMPLOYEE,
        )
        raise CustomerLimitExceededError(
            f"Employee {employee_id} already has the maximum of "
            f"{MAX_CUSTOMERS_PER_EMPLOYEE} customers. Cannot add another customer."
        )
