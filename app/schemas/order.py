import re
from decimal import Decimal
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from app.models.order import OrderStatus

PHONE_REGEX = re.compile(r"^(\+7|7|8)?[\s\-]?\(?[489][0-9]{2}\)?[\s\- ]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$")

class OrderCreate(BaseModel):
    shipping_address: str 
    contact_phone: str 

    @field_validator("contact_phone")
    @classmethod
    def validate_order_phone(cls, value: str) -> str:
        clean_phone = value.strip()
        if not PHONE_REGEX.match(clean_phone):
            raise ValueError("Некорректный номер телефона получателя заказа")
        return clean_phone

class OrderItemRead(BaseModel):
    id: int
    product_id: int
    quantity: int
    price_at_time: Decimal

    class Config:
        from_attributes = True

class OrderRead(BaseModel):
    id: int
    user_id: int
    created_at: datetime
    status: OrderStatus
    total_amount: Decimal
    shipping_address: str
    contact_phone: str
    items: list[OrderItemRead]

    class Config:
        from_attributes = True

