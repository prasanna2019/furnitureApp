from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy import LargeBinary, String, Integer, CheckConstraint
from sqlalchemy.orm import validates
from typing import List

class Base(DeclarativeBase):
    pass


class Employee(Base):
    __tablename__= 'employee'
    id: Mapped[int]= mapped_column(primary_key= True)
    firstname: Mapped[str]= mapped_column(String(30), nullable= False)
    lastname: Mapped[str]= mapped_column(String(70), nullable= False)
    password: Mapped[str]= mapped_column(String, nullable= False)

    
    age:Mapped[int]= mapped_column(Integer)
    __table_args__ = (
        CheckConstraint("age > 18", name="check_age_gt_18"),
    )
    email: Mapped[str]= mapped_column(String(30), unique= True)

    @validates('email')
    def validate_email(self, key, address):
        # Check if the address contains an '@' symbol
        if '@' not in address:
            raise ValueError("Email address must contain an @ sign.")
        
        # You can also perform additional logic, e.g., length checks
        if len(address) < 5:
             raise ValueError(f"{key} must be at least 5 characters long.")

        return address # Must return the value
    
    def to_dict(self):
        return {
        column.name: getattr(self, column.name)
        for column in self.__table__.columns
        }


    @classmethod
    def list_to_dict(cls, employees: List["Employee"]):

        return [emp.to_dict() for emp in employees]

    

