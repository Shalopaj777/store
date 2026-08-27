from datetime import datetime
from decimal import Decimal
from typing import Optional, Self
from pydantic import BaseModel, Field, model_validator


class PromotionBase(BaseModel):
    name: str = Field(max_length=255)
    description: Optional[str] = Field(None)
    discount_type: str = Field(max_length=50)
    discount_value: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    start_date: datetime
    end_date: datetime
    is_active: bool = Field(default=True)
    applicable_to: str = Field(max_length=50)


class PromotionCreate(PromotionBase):
    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.start_date >= self.end_date:
            raise ValueError("Дата начала (start_date) должна быть строго меньше даты окончания (end_date)")
        return self

class PromotionUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    discount_type: Optional[str] = Field(None, max_length=50)
    discount_value: Optional[Decimal] = Field(None, gt=0)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None
    applicable_to: Optional[str] = Field(None, max_length=50)

    @model_validator(mode="after")
    def validate_dates_update(self) -> Self:
        if self.start_date is not None and self.end_date is not None:
            if self.start_date >= self.end_date:
                raise ValueError("Дата начала (start_date) должна быть строго меньше даты окончания (end_date)")
        return self

class PromotionResponse(PromotionBase):
    id: int

    class Config:
        from_attributes = True

class PromotionApplyRequest(BaseModel):
    product_ids: list[int] | None = None   
    category_ids: list[int] | None = None

