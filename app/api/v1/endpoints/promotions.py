from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import promotion as crud_promotion
from app.schemas.promotion import PromotionCreate, PromotionUpdate, PromotionResponse, PromotionApplyRequest

router = APIRouter(prefix="/promotion", tags=["Акции и скидки"])

@router.post("/create", response_model=PromotionResponse, status_code=status.HTTP_201_CREATED)
async def create_promotion(promotion_data: PromotionCreate, db: AsyncSession = Depends(get_db)):
    return await crud_promotion.create_promotion(promotion_data, db)

@router.get("/list")
async def get_promotion(skip: int = 0, limit: int = 100, sort_by: str = "id", order: str = "asc", db: AsyncSession = Depends(get_db)):
    return await crud_promotion.get_promotion(db, skip, limit, sort_by, order)

@router.patch("/update/{promotion_id}", response_model=PromotionResponse)
async def update_promotion(promotion_id: int, promotion_data: PromotionUpdate, db: AsyncSession = Depends(get_db)):
    return await crud_promotion.update_promotion(db, promotion_id, promotion_data)
        

@router.delete("/delete/{promotion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_promotion(promotion_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_promotion.delete_promotion(db, promotion_id)      

@router.post("/apply/{promotion_id}", status_code=status.HTTP_200_OK)
async def apply_promotion(promotion_id: int, payload: PromotionApplyRequest, db: AsyncSession = Depends(get_db)):
    return await crud_promotion.apply_promotion(promotion_id, payload, db)
        

