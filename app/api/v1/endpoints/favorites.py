from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import favorite as crud_favorite
from app.schemas.favorite import *

router = APIRouter(prefix="/favorite", tags=["Избранное"])

@router.post("/add", response_model=FavoriteRead, status_code=status.HTTP_201_CREATED)
async def add_to_favorites(favorite_data: FavoriteCreate, user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_favorite.add_to_favorites(favorite_data, user_id, db)
        
@router.delete("/delete/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_favorite(product_id: int, user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_favorite.delete_favorite(product_id, user_id, db)        

@router.get("/info", response_model=FullFavoriteRead)
async def get_favorite(user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_favorite.get_favorite(user_id, db)
        