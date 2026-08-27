from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class AddressBase(BaseModel):
    country: str 
    city: str 
    street: str 
    house: str 
    apartment: Optional[str]  
    postal_code: str | None = None
    is_default: bool = Field(default=True)

class AddressCreate(AddressBase):
    pass

class AddressUpdate(BaseModel):
    country: Optional[str] = None 
    city: Optional[str] = None 
    street: Optional[str] = None 
    house: Optional[str] = None
    apartment: Optional[str] = None 
    postal_code: Optional[str] = None 
    is_default: Optional[bool] = Field(default=True)

class AddressResponse(AddressBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True