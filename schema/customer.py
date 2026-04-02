from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import Optional

class CustomerSchema(BaseModel):
    employee_id: int = Field(gt=0, description="Assigning employee (max 6 customers each).")
    firstname: str = Field(max_length=30)
    lastname: str = Field(max_length=70)
    email: EmailStr = Field(max_length=50)
    phone: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = Field(default=None, max_length=255)

    model_config = ConfigDict(from_attributes=True)

    def as_orm_dict(self) -> dict:
        # Only include fields relevant for ORM creation
        return self.model_dump()

class CustomerUpdateSchema(BaseModel):
    employee_id: Optional[int] = Field(default=None, gt=0)
    firstname: Optional[str] = Field(default=None, max_length=30)
    lastname: Optional[str] = Field(default=None, max_length=70)
    email: Optional[EmailStr] = Field(default=None, max_length=50)
    phone: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = Field(default=None, max_length=255)

    model_config = ConfigDict(from_attributes=True)

    def as_orm_dict(self) -> dict:
        # Only include fields that are set (for partial update)
        return self.model_dump(exclude_unset=True)

class CustomerResponse(BaseModel):
    data: Optional[CustomerSchema] = None
    error: Optional[str] = None
    correlation_id: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)
