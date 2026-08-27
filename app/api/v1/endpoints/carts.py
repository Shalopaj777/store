from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import cart as crud_cart
from app.schemas.cart import CartItemCreate, CartItemRead, CartItemUpdate, FullCartRead

router = APIRouter(prefix="/cart", tags=["Корзина"])

@router.post("/add/", response_model=CartItemRead, status_code=status.HTTP_201_CREATED)
async def add_item_to_cart(item_data: CartItemCreate, user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_cart.add_item_to_cart(item_data, user_id, db)
        
@router.delete("/delete/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item_from_cart(product_id: int, user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_cart.delete_item_from_cart(product_id, user_id, db)
        
@router.delete("/clear", status_code=status.HTTP_204_NO_CONTENT)
async def clear_cart(user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_cart.clear_cart(user_id, db)
        
@router.put("/update/{product_id}", response_model=CartItemRead)
async def update_item_quantity(product_id: int, item_data: CartItemUpdate, user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_cart.update_item_quantity(product_id, item_data, user_id, db)
        
@router.get("/info", response_model=FullCartRead)
async def get_cart(user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_cart.get_cart(user_id, db)
        
