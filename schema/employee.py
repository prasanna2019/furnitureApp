from __future__ import annotations

from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


class EmployeeSchema(BaseModel):
    firstname: str = Field(max_length=20)
    lastname: str = Field(max_length=20)
    email: EmailStr
    age: int = Field(gt=17)
    password: str = Field(min_length=6)

    model_config = ConfigDict(from_attributes=True)

    def as_orm_dict(self) -> dict:
        return self.model_dump()


class EmployeeUpdateSchema(BaseModel):
    firstname: Optional[str] = Field(default=None, max_length=20)
    lastname: Optional[str] = Field(default=None, max_length=20)
    email: Optional[EmailStr] = None
    age: Optional[int] = Field(default=None, gt=17)
    password: Optional[str] = Field(default=None, min_length=6)

    model_config = ConfigDict(from_attributes=True)

    def as_orm_dict(self) -> dict:
        return self.model_dump(exclude_unset=True)


class EmployeeListResponse(BaseModel):
    content: list[EmployeeSchema]


class StandardResponse(BaseModel, Generic[T]):
    data: Optional[T] = None
    error: Optional[str] = None
    correlation_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)




