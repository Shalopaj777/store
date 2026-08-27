from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.promotion import Promotion
from app.models.category import Category
from app.models.product import Product, Product_promotion_association
from app.schemas.promotion import PromotionCreate, PromotionUpdate, PromotionApplyRequest
from sqlalchemy import select, delete, func
from sqlalchemy.orm import joinedload, selectinload  
from decimal import Decimal 


async def create_promotion(promotion_data: PromotionCreate, db: AsyncSession):
    new_promotion = Promotion(**promotion_data.model_dump())
    
    db.add(new_promotion)
    await db.commit()
    await db.refresh(new_promotion) 
    
    return new_promotion

async def get_promotion(db: AsyncSession, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "asc"):
    
    stmt = select(Promotion)
    
    sort_column = getattr(Promotion, sort_by, None)
    
    if sort_column is None:
            
        sort_column = Promotion.id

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

async def update_promotion(db: AsyncSession, promotion_id: int, promotion_data: PromotionUpdate):
    result = await db.execute(select(Promotion).where(Promotion.id == promotion_id))
    promotion = result.scalar_one_or_none()
    if not promotion:
       raise HTTPException(status_code = 404, detail = 'Акция не найдена')   

    update_data = promotion_data.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(promotion, key, value)
        
    await db.commit()
    await db.refresh(promotion)
    
    return promotion    

async def delete_promotion(db: AsyncSession, promotion_id: int):
    result = await db.execute(select(Promotion).where(Promotion.id == promotion_id))
    promotion = result.scalar_one_or_none()
    if not promotion:
        raise HTTPException(status_code = 404, detail = 'Акция не найдена')

    await db.delete(promotion)
    await db.commit()

async def apply_promotion(promotion_id: int, payload: PromotionApplyRequest, db: AsyncSession):

    promotion_query = await db.execute(select(Promotion).where(Promotion.id == promotion_id).options(selectinload(Promotion.products)))
    promotion = promotion_query.scalar_one_or_none()

    if not promotion:
        raise HTTPException(status_code=404, detail="Акция не найдена")

    products_to_bind = []

    if promotion.applicable_to == "all":
        products_query = await db.execute(select(Product))
        products_to_bind = products_query.scalars().all()

    elif promotion.applicable_to == "category":
        if not payload.category_ids:
            raise HTTPException(status_code=400, detail="Для типа 'category' необходимо передать список category_ids")

        products_query = await db.execute(select(Product).where(Product.category_id.in_(payload.category_ids)))
        products_to_bind = products_query.scalars().all()

    elif promotion.applicable_to == "product":
        if not payload.product_ids:
            raise HTTPException(status_code=400, detail="Для типа 'product' необходимо передать список product_ids")

        products_query = await db.execute(select(Product).where(Product.id.in_(payload.product_ids)))
        products_to_bind = products_query.scalars().all()
    
    else:
        raise HTTPException(status_code=400, detail=f"Неизвестный тип применимости акции: {promotion.applicable_to}")

    if not products_to_bind:
        raise HTTPException(status_code=404, detail="Не найдено ни одного товара для применения акции")

    existing_product_ids = {p.id for p in promotion.products}
    
    for product in products_to_bind:
        if product.id not in existing_product_ids:
            promotion.products.append(product)

    await db.commit()

    return {
        "status": "success",
        "message": f"Акция '{promotion.name}' успешно применена",
        "applied_to_products_count": len(products_to_bind)
    }