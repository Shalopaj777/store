from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.category import Category
from app.models.product import Product
from app.schemas.category import CategoryCreate, CategoryUpdate
from sqlalchemy import select


async def create_category(db: AsyncSession, category_data: CategoryCreate):
    db_category = Category(**category_data.model_dump())
    db.add(db_category)
    await db.commit()
    await db.refresh(db_category)

    return db_category

async def get_categorys(db: AsyncSession, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "asc"):
    
    stmt = select(Category)
    
    sort_column = getattr(Category, sort_by, None)

    if sort_column is None:
            
        sort_column = Category.id

    if order == "desc":
        stmt = stmt.order_by(sort_column.desc())
    else:
        stmt = stmt.order_by(sort_column.asc())

    if skip:
        stmt = stmt.offset(skip)

    if limit:
        stmt = stmt.limit(limit)
 
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_category(db: AsyncSession, category_id: int):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code = 404, detail = 'Категория не найдена')  
        
    await db.commit()
    await db.refresh(category)
    
    return category

async def update_category(db: AsyncSession, category_id: int, category_data: CategoryUpdate):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code = 404, detail = 'Категория не найдена')  

    update_data = category_data.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(category, key, value)
        
    await db.commit()
    await db.refresh(category)
    
    return category 

async def delete_category(category_id: int, db: AsyncSession):    
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code = 404, detail = 'Категория не найдена')
    
    products = await db.execute(select(Product.id).where(Product.category_id == category_id))
    result_products = products.scalar_one_or_none()
    
    if result_products:
        raise HTTPException(status_code = 409, detail="Невозможно удалить категорию: в ней содержатся товары")
    
    await db.delete(category)
    await db.commit()
    
    