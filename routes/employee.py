from __future__ import annotations

import os

import bcrypt
import structlog
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.crud_utils import create_instance, get_by_id, update_instance
from exceptions.custom_exceptions import ConflictError
from logging_config import get_logger
from models.employee import Employee
from schema.employee import EmployeeSchema, EmployeeUpdateSchema, StandardResponse

logger = get_logger(__name__)
employee_routes = APIRouter()


def hash_password(password: str) -> str:
    salt_rounds = int(os.environ.get("BCRYPT_SALT_ROUNDS", 12))
    salt = bcrypt.gensalt(rounds=salt_rounds)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


@employee_routes.post("/employee/signin", response_model=StandardResponse[EmployeeSchema])
async def employee_signin(
    request: Request, emp: EmployeeSchema, db: AsyncSession = Depends(get_db)
) -> StandardResponse[EmployeeSchema]:
    structlog.contextvars.bind_contextvars(route="employee_signin")
    logger.info(
        "employee_signin_started",
        email=emp.email,
        firstname=emp.firstname,
        lastname=emp.lastname,
    )
    existing_query = select(Employee).where(Employee.email == emp.email)
    existing = (await db.execute(existing_query)).scalar_one_or_none()
    if existing:
        logger.warning("employee_signin_conflict", email=emp.email)
        raise ConflictError("Employee with this email already exists.")

    payload = emp.as_orm_dict()
    payload["password"] = hash_password(emp.password)
    emp_data = await create_instance(Employee, payload, db)
    response_data = EmployeeSchema.model_validate(emp_data)
    logger.info("employee_signin_succeeded", employee_id=emp_data.id, email=emp.email)
    return StandardResponse(
        data=response_data, error=None, correlation_id=request.state.correlation_id
    )


@employee_routes.put(
    "/employee/{id}/edit", response_model=StandardResponse[EmployeeSchema]
)
async def employee_edit(
    request: Request,
    emp: EmployeeUpdateSchema,
    id: int,
    db: AsyncSession = Depends(get_db),
) -> StandardResponse[EmployeeSchema]:
    structlog.contextvars.bind_contextvars(route="employee_edit", employee_id=id)
    update_data = emp.as_orm_dict()
    logger.info("employee_edit_started", employee_id=id, fields=update_data)
    db_employee = await get_by_id(Employee, id, db)
    if "password" in update_data:
        update_data["password"] = hash_password(update_data["password"])
    db_employee = await update_instance(db_employee, update_data, db)
    response_data = EmployeeSchema.model_validate(db_employee)
    logger.info("employee_edit_succeeded", employee_id=id)
    return StandardResponse(
        data=response_data, error=None, correlation_id=request.state.correlation_id
    )



    
    




