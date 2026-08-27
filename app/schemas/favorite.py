from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional

class FavoriteCreate(BaseModel):
    product_id: int 


class FavoriteProductInfo(BaseModel):
    id: int
    name: str
    price: float
    average_rating: float          
    discount: float                
    final_price: float

    class Config:
        from_attributes = True

class FavoriteRead(BaseModel):
    id: int
    user_id: int
    product_id: int
    added_at: datetime
    products: FavoriteProductInfo

    class Config:
        from_attributes = True

class FavoriteItemRead(BaseModel):
    id: int
    added_at: datetime
    products: FavoriteProductInfo
    
    class Config:
        from_attributes = True

class FullFavoriteRead(BaseModel):
    user_id: int
    items: list[FavoriteItemRead] = []

    class Config:
        from_attributes = True



    

