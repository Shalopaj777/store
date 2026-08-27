from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import user as crud_user
from app.schemas.user import UserCreate, UserResponse, UserUpdate, PasswordChange
from app.schemas.address import AddressResponse
from typing import List

router = APIRouter(prefix="/user", tags=["Пользователи"])

@router.post("/create", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db: AsyncSession = Depends(get_db)):
    return await crud_user.create_user(user, db)

@router.get("/list", response_model=list[UserResponse])
async def get_all_users(db: AsyncSession = Depends(get_db), skip: int = 0, limit: int = 100, sort_by: str = "id", order: str = "asc", search: str | None = None):
    return await crud_user.get_all_users(db, skip, limit, sort_by, order, search)

@router.get("/get/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_user.get_user(db, user_id)        

@router.get("/address/{user_id}", response_model=List[AddressResponse])
async def get_user_addresses(user_id: int, skip: int = 0, limit: int = 100, sort_by: str = "id", order: str = "desc", db: AsyncSession = Depends(get_db)):
    return await crud_user.get_user_addresses(db, user_id, skip, limit, sort_by, order)

@router.patch("/update/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user_data: UserUpdate, db: AsyncSession = Depends(get_db)):
    return await crud_user.update_user(db, user_id, user_data)
        
@router.delete("/delete/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_user.delete_user(user_id, db)
        
@router.put("/change_password/{user_id}")
async def change_user_password(user_id: int, password_data: PasswordChange, db: AsyncSession = Depends(get_db)):
    return await crud_user.change_user_password(db, user_id, password_data)
        