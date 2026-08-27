from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional



class CartItemCreate(BaseModel):
    product_id: int 
    quantity: int = Field(default=1, gt=0)


class CartItemRead(BaseModel):
    id: int
    cart_id: int
    product_id: int
    quantity: int
    added_at: datetime

    class Config:
        from_attributes = True

class CartItemUpdate(BaseModel):
    quantity: int = Field(gt=0)

class CategoryInfo(BaseModel):
    id: int
    name: str 

    class Config:
        from_attributes = True

class CartProductInfo(BaseModel):
    id: int
    name: str
    description: str
    price: float
    average_rating: float  
    discount: float        
    final_price: float  
    categorys: CategoryInfo

    class Config:
        from_attributes = True

class CartItemDetailedRead(BaseModel):
    quantity: int
    added_at: datetime
    products: CartProductInfo  
    item_total_price: float  

    class Config:
        from_attributes = True

class FullCartRead(BaseModel):
    user_id: int
    items: list[CartItemDetailedRead] = []
    total_quantity: int
    total_price: float 

    class Config:
        from_attributes = True