from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import order as crud_order
from app.schemas.order import OrderCreate, OrderRead

router = APIRouter(prefix="/ordrer", tags=["Заказы"])

@router.post("/create", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def create_order(order_data: OrderCreate, user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_order.create_order(order_data, user_id, db)

@router.get("/list")
async def get_user_orders(user_id: int, db: AsyncSession = Depends(get_db), skip: int = 0, limit: int = 100, sort_by: str = "Order.id", order: str = "desc"):
    return await crud_order.get_user_orders(user_id, db, skip, limit, sort_by, order)

@router.get("/get/{order_id}")
async def get_order(order_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_order.get_order(order_id, db)  
        