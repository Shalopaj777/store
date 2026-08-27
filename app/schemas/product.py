from pydantic import BaseModel, Field, computed_field
from datetime import datetime
from typing import Optional, List
from decimal import Decimal



class ProductBase(BaseModel):
    name: str
    category_id: int
    price: float = 0.0
    description: str | None = None
    stock: int = 0

class ProductCreate(ProductBase):
    name: str = Field(min_length=3, max_length=100)
    category_id: int
    price: float = Field(gt=0)
    description: str | None = None
    stock: int = Field(ge=0)

class PromotionInfo(BaseModel):
    id: int
    name: str
    discount_type: str
    discount_value: Decimal
    start_date: datetime
    end_date: datetime
    is_active: bool

    class Config:
        from_attributes = True


class ProductResponseInfo(ProductBase):
    id: int
    created_at: datetime
    average_rating: float
    discount: float          
    final_price: float
    applied_promotions: List[PromotionInfo] = []      

    class Config:
        from_attributes = True

class ProductResponse(ProductBase):
    id: int
    created_at: datetime      

    class Config:
        from_attributes = True

class ProductUpdate(ProductBase):
    name: Optional[str]= Field(min_length=3, max_length=100) 
    price: Optional[float] = Field(gt=0)
    description: Optional[str] 
    stock: Optional[int] = Field(ge=0)

