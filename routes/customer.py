from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.crud_utils import create_instance, get_by_id, update_instance
from exceptions.custom_exceptions import ConflictError
from logging_config import get_logger
from models.customer import Customer
from models.employee import Employee
from schema.customer import CustomerResponse, CustomerSchema, CustomerUpdateSchema
from services.customer_limits import ensure_employee_can_accept_customer
from tasks.email_tasks import send_welcome_email

logger = get_logger(__name__)
customer_routes = APIRouter()


@customer_routes.post("/customer/add", response_model=CustomerResponse)
async def add_customer(
    request: Request, customer: CustomerSchema, db: AsyncSession = Depends(get_db)
) -> CustomerResponse:
    structlog.contextvars.bind_contextvars(route="add_customer")
    logger.info(
        "add_customer_started",
        employee_id=customer.employee_id,
        email=customer.email,
        firstname=customer.firstname,
        lastname=customer.lastname,
    )

    await get_by_id(Employee, customer.employee_id, db)
    await ensure_employee_can_accept_customer(db, customer.employee_id)

    stmt = select(Customer).where(Customer.email == customer.email)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing:
        logger.warning(
            "add_customer_email_conflict",
            email=customer.email,
            employee_id=customer.employee_id,
        )
        raise ConflictError("Customer with this email already exists.")

    new_customer = await create_instance(Customer, customer.as_orm_dict(), db)

    try:
        send_welcome_email.delay(
            "noreply@furnitureapp.com", customer.email, customer.firstname
        )
    except Exception as exc:
        logger.warning(
            "welcome_email_enqueue_failed",
            customer_email=customer.email,
            error=str(exc),
        )

    logger.info(
        "add_customer_succeeded",
        customer_id=new_customer.id,
        employee_id=new_customer.employee_id,
        email=customer.email,
    )
    return CustomerResponse(
        data=CustomerSchema.model_validate(new_customer),
        error=None,
        correlation_id=request.state.correlation_id,
    )


@customer_routes.put("/customer/{id}/update", response_model=CustomerResponse)
async def update_customer(
    request: Request,
    id: int,
    customer: CustomerUpdateSchema,
    db: AsyncSession = Depends(get_db),
) -> CustomerResponse:
    structlog.contextvars.bind_contextvars(route="update_customer", customer_id=id)
    update_data = customer.as_orm_dict()
    logger.info("update_customer_started", customer_id=id, fields=update_data)

    db_customer = await get_by_id(Customer, id, db)
    new_emp = update_data.get("employee_id")
    if new_emp is not None and new_emp != db_customer.employee_id:
        await get_by_id(Employee, new_emp, db)
        await ensure_employee_can_accept_customer(db, new_emp)

    db_customer = await update_instance(db_customer, update_data, db)
    logger.info(
        "update_customer_succeeded",
        customer_id=id,
        employee_id=db_customer.employee_id,
    )
    return CustomerResponse(
        data=CustomerSchema.model_validate(db_customer),
        error=None,
        correlation_id=request.state.correlation_id,
    )
