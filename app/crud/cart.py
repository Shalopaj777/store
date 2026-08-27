from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.product import Product, Product_promotion_association
from app.models.promotion import Promotion
from app.models.user import User
from app.models.review import Review
from app.models.category import Category, Category_promotion_association
from app.schemas.product import ProductCreate, ProductUpdate
from app.models.cart import Cart, CartItem
from app.schemas.cart import CartItemCreate, CartItemRead, CartItemUpdate, FullCartRead
from sqlalchemy import select, delete, case, func, or_
from sqlalchemy.orm import joinedload, selectinload
from app.crud.product import calculate_best_discount, get_active_promotions_for_product, get_category_with_parents, get_promotions_for_product_ids, enrich_products_with_discounts

async def add_item_to_cart(item_data: CartItemCreate, user_id: int, db: AsyncSession):

    product_query = await db.execute(select(Product).where(Product.id == item_data.product_id))
    product = product_query.scalar_one_or_none()
    
    if not product:
        raise HTTPException(status_code = 404, detail="Товар не найден")

    cart_query = await db.execute(select(Cart).where(Cart.user_id == user_id))
    cart = cart_query.scalar_one_or_none()
    
    if not cart:
        cart = Cart(user_id = user_id)
        db.add(cart) 
    
    item_query = await db.execute(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.product_id == item_data.product_id))
    items = item_query.scalar_one_or_none()
    
    if items:
        current_in_cart = items.quantity 
    else:
        current_in_cart = 0
    
    requested_total = current_in_cart + item_data.quantity
    
    if requested_total > product.stock:
        raise HTTPException(status_code = 400, detail=f"Недостаточно товара на складе. Доступно: {product.stock}, в вашей корзине: {current_in_cart}.")
    
    if items:
        items.quantity = requested_total
        cart_item = items

    else:
        
        cart_item = CartItem(
            cart_id=cart.id,
            product_id=item_data.product_id,
            quantity=item_data.quantity
        )
        db.add(cart_item)
    
    await db.commit()
    await db.refresh(cart_item)
    
    return cart_item

async def delete_item_from_cart(product_id: int, user_id: int, db: AsyncSession):

    cart_query = await db.execute(select(Cart).where(Cart.user_id == user_id))
    cart = cart_query.scalar_one_or_none()

    if not cart:
        raise HTTPException(status_code = 404, detail="Корзина для этого пользователя не найдена")

    item_query = await db.execute(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.product_id == product_id))
    cart_item = item_query.scalar_one_or_none()

    if not cart_item:
        raise HTTPException(status_code = 404, detail="Товар с таким ID отсутствует в корзине")

    await db.delete(cart_item)
    await db.commit()

async def clear_cart(user_id: int, db: AsyncSession):
    cart_query = await db.execute(select(Cart).where(Cart.user_id == user_id))
    cart = cart_query.scalar_one_or_none()

    if not cart:
        raise HTTPException(status_code = 404, detail="Корзина не найдена")

    await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id)) 
    await db.commit()

async def update_item_quantity(product_id: int, item_data: CartItemUpdate, user_id: int, db: AsyncSession):

    product_query = await db.execute(select(Product).where(Product.id == product_id))
    product = product_query.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code = 404, detail="Товар не найден на складе")
    
    if item_data.quantity > product.stock:
        raise HTTPException(status_code = 400, detail=f"Недостаточно товара на складе. Доступно: {product.stock}, запрошено: {item_data.quantity}")

    cart_query = await db.execute(select(Cart).where(Cart.user_id == user_id))
    cart = cart_query.scalar_one_or_none()

    if not cart:
        raise HTTPException(status_code = 404, detail="Корзина не найдена")

    item_query = await db.execute(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.product_id == product_id))
    cart_item = item_query.scalar_one_or_none()

    if not cart_item:
        raise HTTPException(status_code = 404, detail="Этот товар отсутствует в вашей корзине")

    cart_item.quantity = item_data.quantity

    await db.commit()
    await db.refresh(cart_item)

    return cart_item

async def get_cart(user_id: int, db: AsyncSession):

    stmt = (
        select(
            CartItem,
            Product,
            Category,
            func.coalesce(func.round(func.avg(Review.rating), 2), 0.0).label("sql_avg_rating")
        )
        .join(Cart, CartItem.cart_id == Cart.id)
        .join(Product, CartItem.product_id == Product.id)
        .outerjoin(Category, Product.category_id == Category.id)
        .outerjoin(Review, Product.id == Review.product_id)
        .where(Cart.user_id == user_id)
        .group_by(CartItem.id, Product.id, Category.id)
    )
    
    result = await db.execute(stmt)
    rows = result.all()

    if not rows:
        return {
            "user_id": user_id,
            "items": [],
            "total_quantity": 0,
            "total_price": 0.0
        }

    products_list = []
    items_meta_map = {} 
    
    for row in rows:
        item = row.CartItem
        product = row.Product
        category = row.Category
        avg_rating = float(row.sql_avg_rating)
        
        product.__dict__["average_rating"] = avg_rating
        product.__dict__["cached_category"] = category
        
        products_list.append(product)
        
        items_meta_map[product.id] = {
            "quantity": item.quantity,
            "added_at": item.added_at
        }

    enriched_products = await enrich_products_with_discounts(products_list, db)

    formatted_items = []
    total_quantity = 0
    total_price = 0.0

    for product in enriched_products:
        meta = items_meta_map[product.id]
        quantity = meta["quantity"]
        
        final_price = product.__dict__["final_price"]
        item_total_price = round(quantity * final_price, 2)
        
        total_quantity += quantity
        total_price += item_total_price

        category_obj = product.__dict__["cached_category"]
        category_data = {
            "id": category_obj.id,
            "name": category_obj.name
        } if category_obj else {"id": 0, "name": "Без категории"}

        formatted_items.append({
            "quantity": quantity,
            "added_at": meta["added_at"],
            "item_total_price": item_total_price,
            "products": {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": float(product.price),
                "categorys": category_data, # Сохраняем имя вашего поля для Pydantic
                "average_rating": product.__dict__["average_rating"],
                "discount": product.__dict__["discount"],
                "final_price": final_price
            }
        })

    return {
        "user_id": user_id,
        "items": formatted_items,
        "total_quantity": total_quantity,
        "total_price": round(total_price, 2)
    }

# async def get_cart(user_id: int, db: AsyncSession):
#     query = await db.execute(select(Cart).where(Cart.user_id == user_id).options(joinedload(Cart.items).joinedload(CartItem.products).joinedload(Product.categorys)))
#     cart = query.unique().scalar_one_or_none()

#     if not cart:
#         return FullCartRead(
#             id=0, 
#             user_id=user_id,
#             items=[],
#             total_quantity=0, 
#             total_price=0.0
#         )

#     total_quantity = 0
#     total_price = 0.0

#     for item in cart.items:
#         item.item_total_price = item.quantity * item.products.price

#         total_quantity += item.quantity
#         total_price += item.item_total_price

#     cart.total_quantity = total_quantity
#     cart.total_price = total_price

#     return cart

# async def get_cart(user_id: int, db: AsyncSession):
    
#     now = func.now()

#     result = await db.execute(select(User).where(User.id == user_id))
#     user = result.scalar_one_or_none()
    
#     if not user:
#         raise HTTPException(status_code = 404, detail = 'Пользователь не найден')

#     query = await db.execute(select(Cart).where(Cart.user_id == user_id).options(joinedload(Cart.items).joinedload(CartItem.products)
#                                         .joinedload(Product.categorys),selectinload(Cart.items, CartItem.products, Product.reviews)))
#     cart = query.unique().scalar_one_or_none()

#     if not cart or not cart.items:
#         return {
#             "user_id": user_id,
#             "items": [],
#             "total_quantity": 0,
#             "total_price": 0.0
#         }

#     products_list = [item.products for item in cart.items if item.products]

#     if not products_list:
#         return {
#             "user_id": user_id,
#             "items": [],
#             "total_quantity": 0,
#             "total_price": 0.0
#         }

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

#     formatted_items = []
#     total_quantity = 0
#     total_price = 0.0

#     for item in cart.items:
#         product = item.products
        
#         if not product:
#             continue

#         # Вычисление среднего рейтинга (из предзагруженной памяти)
#         prod_reviews = product.reviews
        
#         if not prod_reviews:
#             avg_rating = 0.0
        
#         else:
#             avg_rating = round(sum(r.rating for r in prod_reviews) / len(prod_reviews), 2)

#         max_discount = 0.0
#         product_parents = category_parents_map.get(product.category_id, [product.category_id])
        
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

#         item_total_price = round(item.quantity * final_price, 2)

#         total_quantity += item.quantity
#         total_price += item_total_price

#         # Мапим категорию
#         category_data = {
#             "id": product.categorys.id,
#             "name": product.categorys.name
#         } if product.categorys else {"id": 0, "name": "Без категории"}

#         product_data = {
#             "id": product.id,
#             "name": product.name,
#             "description": product.description,
#             "price": product.price,
#             "categorys": category_data,
#             "average_rating": avg_rating,
#             "discount": final_discount,
#             "final_price": final_price
#         }

#         item_data = {
#             "quantity": item.quantity,
#             "added_at": item.added_at,
#             "products": product_data,
#             "item_total_price": item_total_price
#         }
        
#         formatted_items.append(item_data)


#     return {
#         "user_id": user_id,
#         "items": formatted_items,
#         "total_quantity": total_quantity,
#         "total_price": round(total_price, 2)
#     }