from __future__ import annotations

from typing import Any, TypeVar

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.custom_exceptions import ConflictError, ResourceNotFoundError
from logging_config import get_logger

logger = get_logger(__name__)

ModelType = TypeVar("ModelType")


async def create_instance(
    model: type[ModelType], data: dict[str, Any], db: AsyncSession
) -> ModelType:
    instance = model(**data)
    db.add(instance)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        logger.warning(
            "create_instance_integrity_error",
            model=model.__name__,
            data_keys=list(data.keys()),
            error=str(exc),
        )
        raise ConflictError(f"{model.__name__} violates database constraints.") from exc
    await db.refresh(instance)
    return instance


async def get_by_id(model: type[ModelType], id: int, db: AsyncSession) -> ModelType:
    stmt = select(model).where(model.id == id)
    result = await db.execute(stmt)
    instance = result.scalar_one_or_none()
    if not instance:
        logger.info(
            "get_by_id_not_found",
            model=model.__name__,
            id=id,
        )
        raise ResourceNotFoundError(f"{model.__name__} with id {id} was not found.")
    return instance


async def update_instance(
    instance: ModelType, update_data: dict[str, Any], db: AsyncSession
) -> ModelType:
    for key, value in update_data.items():
        setattr(instance, key, value)
    db.add(instance)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        logger.warning(
            "update_instance_integrity_error",
            update_keys=list(update_data.keys()),
            error=str(exc),
        )
        raise ConflictError("Update violates database constraints.") from exc
    await db.refresh(instance)
    return instance
