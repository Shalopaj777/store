from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import product as crud_product
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate, ProductResponseInfo
from app.schemas.review import ReviewResponse
from typing import List

router = APIRouter(prefix="/product", tags=["Продукты"])

@router.post("/create", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(product: ProductCreate,db: AsyncSession = Depends(get_db)):
    return await crud_product.create_product(db, product)

@router.get("/get/{product_id}")
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_product.get_product(db, product_id)

@router.get("/list")
async def get_products(skip: int = 0, limit: int = 100, sort_by: str = "id", order: str = "asc",
                       category_id: int | None=None, search: str | None = None, price_min: float | None = None,
                       price_max: float | None = None, in_stock: bool | None = None, db: AsyncSession = Depends(get_db)):
    return await crud_product.get_products(db, skip, limit, sort_by, order, category_id, search, price_min, price_max, in_stock)

@router.patch("/update/{product_id}", response_model=ProductResponse)
async def update_product(product_id: int, product_data: ProductUpdate, db: AsyncSession = Depends(get_db)):
    return await crud_product.update_product(db, product_id, product_data)       

@router.delete("/delete/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(product_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_product.delete_product(db, product_id)
        
@router.get("/reviews/{product_id}", response_model=List[ReviewResponse])
async def get_product_reviews(product_id: int, skip: int = 0, limit: int = 100, sort_by: str = "Review.id", order: str = "desc", db: AsyncSession = Depends(get_db)):
    return await crud_product.get_product_reviews(db, product_id, skip, limit, sort_by, order)
        