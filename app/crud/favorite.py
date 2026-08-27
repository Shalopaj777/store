from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.product import Product, Product_promotion_association
from app.schemas.product import ProductCreate, ProductUpdate
from app.models.favorite import Favorite
from app.models.user import User
from app.models.review import Review
from app.models.promotion import Promotion
from app.models.category import Category, Category_promotion_association
from app.schemas.favorite import FavoriteCreate, FavoriteRead, FullFavoriteRead
from sqlalchemy import select, delete, case, func, or_, and_
from sqlalchemy.orm import joinedload, selectinload
from app.crud.product import calculate_best_discount, get_active_promotions_for_product, get_category_with_parents, get_promotions_for_product_ids, enrich_products_with_discounts


async def add_to_favorites(favorite_data: FavoriteCreate, user_id: int, db: AsyncSession):

    product_stmt = select(
        Product,
        func.coalesce(func.round(func.avg(Review.rating), 2), 0.0).label("sql_avg_rating")
    ).outerjoin(Review, Product.id == Review.product_id).where(Product.id == favorite_data.product_id).group_by(Product.id)
    
    product_res = await db.execute(product_stmt)
    mapping = product_res.mappings().first()
    
    if not mapping:
        raise HTTPException(status_code=404, detail="Товар не найден")
        
    product = mapping["Product"]
    avg_rating = float(mapping["sql_avg_rating"])

    favorite_stmt = await db.execute(select(Favorite.id).where(Favorite.user_id == user_id, Favorite.product_id == product.id))
    favorites = favorite_stmt.scalar_one_or_none()

    if favorites:
        raise HTTPException(status_code=400, detail="Этот товар уже находится в избранном")

    promotions_map = await get_promotions_for_product_ids(db, [product.id])
    product_promos = promotions_map.get(product.id, [])

    discount = calculate_best_discount(product.price, product_promos)
    final_price = round(float(product.price) - discount, 2)

    new_favorite = Favorite(user_id=user_id, product_id=product.id)
    db.add(new_favorite)
    
    await db.commit()
    await db.refresh(new_favorite)  

    return {
        "id": new_favorite.id,
        "user_id": user_id,                          
        "product_id": product.id,      
        "added_at": new_favorite.added_at,
        "products": {
            "id": product.id,
            "name": product.name,
            "price": float(product.price),
            "average_rating": avg_rating,
            "discount": discount,
            "final_price": final_price
        }
    }

async def delete_favorite(product_id: int, user_id: int, db: AsyncSession):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    favorite_query = await db.execute(select(Favorite).where(Favorite.user_id == user_id, Favorite.product_id == product_id))
    favorites = favorite_query.scalar_one_or_none()

    if not favorites:
        raise HTTPException(status_code = 400, detail="Этого товара нет в избранном")


    await db.delete(favorites)
    await db.commit()

async def get_favorite(user_id: int, db: AsyncSession):

    stmt = (
        select(
            Favorite,
            Product,
            func.coalesce(func.round(func.avg(Review.rating), 2), 0.0).label("sql_avg_rating")
        )
        .join(Product, Favorite.product_id == Product.id)
        .outerjoin(Review, Product.id == Review.product_id)
        .where(Favorite.user_id == user_id)
        .group_by(Favorite.id, Product.id)
    )
    
    result = await db.execute(stmt)
    rows = result.all()

    if not rows:
        return {
            "user_id": user_id,
            "items": []
        }

    products_list = []
    favorites_map = {} 
    
    for row in rows:
        fav = row.Favorite
        product = row.Product
        avg_rating = float(row.sql_avg_rating)
        
        product.__dict__["average_rating"] = avg_rating
        products_list.append(product)
        
        favorites_map[product.id] = {
            "fav_id": fav.id,
            "added_at": fav.added_at
        }

    enriched_products = await enrich_products_with_discounts(products_list, db)

    formatted_items = []
    for product in enriched_products:
        fav_meta = favorites_map[product.id]
        
        formatted_items.append({
            "id": fav_meta["fav_id"],
            "added_at": fav_meta["added_at"],
            "products": {
                "id": product.id,
                "name": product.name,
                "price": float(product.price),
                "average_rating": product.__dict__["average_rating"],
                "discount": product.__dict__["discount"],
                "final_price": product.__dict__["final_price"]
            }
        })

    return {
        "user_id": user_id,
        "items": formatted_items
    }


# async def get_favorite(user_id: int, db: AsyncSession):
    
#     now = func.now()

#     result = await db.execute(select(User).where(User.id == user_id))
#     user = result.scalar_one_or_none()
    
#     if not user:
#         raise HTTPException(status_code = 404, detail = 'Пользователь не найден')

#     query = await db.execute(select(Favorite).where(Favorite.user_id == user_id).options(joinedload(Favorite.products),selectinload(Favorite.products, Product.reviews)))
#     favorites_db = query.scalars().all()

#     if not favorites_db:
#         return {
#                 "user_id": user_id,
#                 "items": []
#             }

#     products_list = [fav.products for fav in favorites_db if fav.products]
    
#     if not products_list:
#         return {
#                 "user_id": user_id,
#                 "items": []
#             }

#     # 2. МАССОВЫЙ РАСЧЕТ ИЕРАРХИИ КАТЕГОРИЙ (На стороне Python)
#     unique_category_ids = list({p.category_id for p in products_list if p.category_id is not None})
#     category_parents_map = {}
    
#     for cat_id in unique_category_ids:
#         parents = [cat_id]
#         current_id = cat_id

#         while current_id:
#             cat_res = await db.execute(select(Category.parent_id).where(Category.id == current_id))
#             parent_id = cat_res.scalar_one_or_none()
            
#             if parent_id and parent_id not in parents:
#                 parents.append(parent_id)
#                 current_id = parent_id

#             else:
#                 break

#         category_parents_map[cat_id] = parents

#     promo_stmt = await db.execute(select(Promotion).where(Promotion.is_active == True, Promotion.start_date <= now, Promotion.end_date >= now))
#     active_promotions = promo_stmt.scalars().all()

#     # 4. СБОРКА ИТОГОВОГО СПИСКА В ВИДЕ СЛОВАРЕЙ (Dict) ДЛЯ PYDANTIC
#     formatted_items = []

#     for fav in favorites_db:
#         product = fav.products
        
#         if not product:
#             continue

#         # Расчет среднего рейтинга
#         prod_reviews = product.reviews
        
#         if not prod_reviews:
#             avg_rating = 0.0

#         else:
#             avg_rating = round(sum(r.rating for r in prod_reviews) / len(prod_reviews), 2)

#         # Расчет скидок по иерархии категорий
#         product_parents = category_parents_map.get(product.category_id, [product.category_id])
#         max_discount = 0.0
        
#         for promo in active_promotions:
#             is_applicable = False
            
#             if promo.applicable_to == "all":
#                 is_applicable = True

#             elif promo.applicable_to == "product":
#                 bind_stmt = select(Product_promotion_association).where(
#                     Product_promotion_association.product_id == product.id,
#                     Product_promotion_association.promotion_id == promo.id
#                 )
#                 bind_res = await db.execute(bind_stmt)
                
#                 if bind_res.scalar_one_or_none():
#                     is_applicable = True
            
#             elif promo.applicable_to == "category":
#                 cat_bind_stmt = select(Category_promotion_association).where(
#                     Category_promotion_association.category_id.in_(product_parents),
#                     Category_promotion_association.promotion_id == promo.id
#                 )
#                 cat_bind_res = await db.execute(cat_bind_stmt)
                
#                 if cat_bind_res.scalar_one_or_none():
#                     is_applicable = True

#             if is_applicable:
#                 if promo.discount_type == "percentage":
#                     current_discount = product.price * (float(promo.discount_value) / 100.0)
                
#                 else:
#                     current_discount = float(promo.discount_value)
                
#                 if current_discount > max_discount:
#                     max_discount = current_discount

#         final_discount = round(min(max_discount, product.price), 2)
#         final_price = round(product.price - final_discount, 2)

#         product_data = {
#             "id": product.id,
#             "name": product.name,
#             "price": product.price,
#             "average_rating": avg_rating,
#             "discount": final_discount,
#             "final_price": final_price
#         }

#         item_data = {
#             "id": fav.id,
#             "added_at": fav.added_at,
#             "products": product_data 
#         }
        
#         formatted_items.append(item_data)

#     return {
#         "user_id": user_id,
#         "items": formatted_items
#     }

# async def add_to_favorites(favorite_data: FavoriteCreate, user_id: int, db: AsyncSession):
#     now = func.now()

#     product_query = await db.execute(select(Product).options(selectinload(Product.reviews)).where(Product.id == favorite_data.product_id))
#     product = product_query.scalar_one_or_none()

#     if not product:
#         raise HTTPException(status_code=404, detail="Товар не найден")

#     favorite_query = await db.execute(select(Favorite).where(Favorite.user_id == user_id, Favorite.product_id == favorite_data.product_id))
#     favorites = favorite_query.scalar_one_or_none()

#     if favorites:
#         raise HTTPException(status_code=400, detail="Этот товар уже находится в избранном")

#     new_favorite = Favorite(
#                             user_id=user_id,
#                             product_id=favorite_data.product_id
#                         )

#     db.add(new_favorite)
#     await db.flush() 

#     # ВЫЧИСЛЯЕМ МАТЕМАТИКУ АКЦИЙ ДЛЯ ЭТОГО ТОВАРА
#     # Находим всю цепочку родительских категорий (снизу вверх)
#     parents = [product.category_id]
#     current_cat_id = product.category_id
#     while current_cat_id:
#         cat_res = await db.execute(select(Category.parent_id).where(Category.id == current_cat_id))
#         parent_id = cat_res.scalar_one_or_none()

#         if parent_id and parent_id not in parents:
#             parents.append(parent_id)
#             current_cat_id = parent_id

#         else:
#             break

#     promo_stmt = await db.execute(select(Promotion).where(Promotion.is_active == True, Promotion.start_date <= now, Promotion.end_date >= now))
#     active_promotions = promo_stmt.scalars().all()

#     # Рассчитываем и ищем строго самую выгодную акцию
#     max_discount = 0.0

#     for promo in active_promotions:
#         is_applicable = False
        
#         if promo.applicable_to == "all":
#             is_applicable = True

#         elif promo.applicable_to == "product":
#             bind_stmt = select(Product_promotion_association).where(
#                 Product_promotion_association.product_id == product.id,
#                 Product_promotion_association.promotion_id == promo.id
#             )

#             bind_res = await db.execute(bind_stmt)
            
#             if bind_res.scalar_one_or_none():
#                 is_applicable = True

#         elif promo.applicable_to == "category":
#             cat_bind_stmt = select(Category_promotion_association).where(
#                 Category_promotion_association.category_id.in_(parents),
#                 Category_promotion_association.promotion_id == promo.id
#             )
#             cat_bind_res = await db.execute(cat_bind_stmt)
            
#             if cat_bind_res.scalar_one_or_none():
#                 is_applicable = True

#         if is_applicable:
            
#             if promo.discount_type == "percentage":
#                 current_discount = product.price * (float(promo.discount_value) / 100.0)

#             else:
#                 current_discount = float(promo.discount_value)
            
#             if current_discount > max_discount:
#                 max_discount = current_discount

#     final_discount = round(min(max_discount, product.price), 2)
#     final_price = round(product.price - final_discount, 2)

#     # Вычисляем средний рейтинг товара из предзагруженного массива отзывов
#     if not product.reviews:
#         avg_rating = 0.0

#     else:
#         avg_rating = round(sum(r.rating for r in product.reviews) / len(product.reviews), 2)

#     await db.commit()

#     return {
#         "id": new_favorite.id,
#         "user_id": user_id,                          
#         "product_id": favorite_data.product_id,      
#         "added_at": new_favorite.added_at or datetime.now(),
#         "products": {
#             "id": product.id,
#             "name": product.name,
#             "price": product.price,
#             "average_rating": avg_rating,
#             "discount": final_discount,
#             "final_price": final_price
#         }
#     }
