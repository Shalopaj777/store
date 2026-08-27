from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.category import Category
from app.models.product import Product
from app.models.review import Review
from app.schemas.review import *
from sqlalchemy import select, delete
from sqlalchemy.orm import joinedload, selectinload


async def create_review(db: AsyncSession, review_data: ReviewCreate, user_id: int):

    query = await db.execute(select(Product).where(Product.id == review_data.product_id))
    product = query.scalar_one_or_none()
    
    if not product:
        raise HTTPException(status_code = 404, detail="Товар не найден")

    review_query = await db.execute(select(Review).where(Review.user_id == user_id, Review.product_id == review_data.product_id))
    reviews = review_query.scalar_one_or_none()
    if reviews:
        raise HTTPException(status_code = 400, detail="Вы уже оставили отзыв на этот товар. Можно оставить только один отзыв.")

    new_review = Review(
        user_id=user_id,
        product_id=review_data.product_id,
        rating=review_data.rating,
        comment=review_data.comment
    )
    db.add(new_review)
    
    await db.commit()
    await db.refresh(new_review)
    return new_review

async def update_review(db: AsyncSession, review_id: int, review_data: ReviewUpdate):

    query = await db.execute(select(Review).where(Review.id == review_id))
    review = query.scalar_one_or_none()

    if not review:
        raise HTTPException(status_code = 404, detail = "Отзыв не найден")

    if review_data.rating is not None:
        review.rating = review_data.rating
        
    if review_data.comment is not None:
        review.comment = review_data.comment

    await db.commit()
    await db.refresh(review)

    return review

async def delete_review(db: AsyncSession, review_id: int):
    query = await db.execute(select(Review).where(Review.id == review_id))
    review = query.scalar_one_or_none()

    if not review:
        raise HTTPException(status_code = 404, detail = "Отзыв не найден")

    await db.delete(review)
    await db.commit()
    
    return review_id