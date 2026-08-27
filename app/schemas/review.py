from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

class ReviewBase(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)

class ReviewCreate(ReviewBase):
    product_id: int 

    class Config:
        from_attributes = True
        
class ReviewUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)

class ReviewResponse(ReviewBase):
    id: int
    user_id: int
    product_id: int
    created_at: datetime

    class Config:
        from_attributes = True