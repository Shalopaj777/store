from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import review as crud_review
from app.schemas.review import *

router = APIRouter(prefix="/review", tags=["Отзывы и рейтинг"])

@router.post("/create", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(review_data: ReviewCreate, user_id: int, db: AsyncSession= Depends(get_db)):
    return await crud_review.create_review(db, review_data, user_id)       

@router.put("/update/{review_id}", response_model=ReviewResponse)
async def update_review(review_id: int, review_data: ReviewUpdate, db: AsyncSession = Depends(get_db)):
    return await crud_review.update_review(db, review_id, review_data)
    
@router.delete("/delete/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(review_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_review.delete_review(db, review_id)
        