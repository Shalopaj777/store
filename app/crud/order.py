from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.product import Product, Product_promotion_association
from app.models.promotion import Promotion
from app.models.category import Category, Category_promotion_association
from app.schemas.product import ProductCreate, ProductUpdate
from app.models.cart import Cart, CartItem
from app.models.review import Review
from app.schemas.cart import CartItemCreate, CartItemRead, CartItemUpdate, FullCartRead
from app.models.order import Order, OrderItem
from app.schemas.order import OrderCreate, OrderRead
from sqlalchemy import select, delete, func, or_
from sqlalchemy.orm import joinedload
from decimal import Decimal
from app.crud.product import calculate_best_discount, get_active_promotions_for_product, get_category_with_parents, get_promotions_for_product_ids, enrich_products_with_discounts
   

async def create_order(order_data: OrderCreate, user_id: int, db: AsyncSession):
    cart_stmt = (select(CartItem).join(Cart, CartItem.cart_id == Cart.id).where(Cart.user_id == user_id))
    cart_items = (await db.execute(cart_stmt)).scalars().all()

    if not cart_items:
        raise HTTPException(status_code=400, detail="Ваша корзина пуста. Невозможно оформить заказ.")

    product_ids = [item.product_id for item in cart_items]

    products_stmt = select(Product).where(Product.id.in_(product_ids)).with_for_update()
    products_res = await db.execute(products_stmt)
    products_map = {p.id: p for p in products_res.scalars().all()}

    promotions_map = await get_promotions_for_product_ids(db, product_ids)

    order_items_to_create = []
    total_amount = Decimal("0.00")

    for item in cart_items:
        product = products_map.get(item.product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Одного из товаров в корзине больше не существует")


        if item.quantity > product.stock:
            raise HTTPException(status_code=400, detail=f"Недостаточно товара '{product.name}' на складе. Доступно: {product.stock}, в корзине: {item.quantity}")
        
        product.stock -= item.quantity

        product_promos = promotions_map.get(product.id, [])

        discount_float = calculate_best_discount(product.price, product_promos)
        
        base_price = Decimal(str(product.price))
        discount_dec = Decimal(str(discount_float))
        
        final_price_at_time = (base_price - discount_dec).quantize(Decimal("0.01"))
        total_amount += final_price_at_time * item.quantity

        order_item = OrderItem(
            product_id=item.product_id,
            quantity=item.quantity,
            price_at_time=final_price_at_time 
        )
        order_items_to_create.append(order_item)

    new_order = Order(
        user_id=user_id,
        total_amount=total_amount.quantize(Decimal("0.01")),
        shipping_address=order_data.shipping_address,
        contact_phone=order_data.contact_phone,
        items=order_items_to_create
    )
    db.add(new_order)

    cart_id = cart_items[0].cart_id
    await db.execute(delete(CartItem).where(CartItem.cart_id == cart_id))
    
    await db.commit()
    
    await db.refresh(new_order, attribute_names=["items"])
    return new_order

async def get_user_orders(user_id: int, db: AsyncSession, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "desc"):

    stmt = select(Order).where(Order.user_id == user_id).options(joinedload(Order.items))
    
    sort_column = getattr(Order, sort_by, None)

    if sort_column is None:
            
        sort_column = Order.id

    if order == "desc":
        stmt = stmt.order_by(sort_column.desc())
    else:
        stmt = stmt.order_by(sort_column.asc())

    if skip:
        stmt = stmt.offset(skip)

    if limit:
        stmt = stmt.limit(limit)

    result = await db.execute(stmt)
    return result.unique().scalars().all()

async def get_order(order_id: int, db: AsyncSession):

    result = await db.execute(select(Order).where(Order.id == order_id).options(joinedload(Order.items).joinedload(OrderItem.products)))
    order = result.unique().scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code = 404, detail="Заказ не найден")
        
    return order


# async def create_order(order_data: OrderCreate, user_id: int, db: AsyncSession):
#     cart_query = await db.execute(select(Cart).where(Cart.user_id == user_id).options(joinedload(Cart.items).joinedload(CartItem.products)))
#     cart = cart_query.unique().scalar_one_or_none()

#     if not cart or not cart.items:
#         raise HTTPException(status_code=400, detail="Ваша корзина пуста. Невозможно оформить заказ.")

#     order_items_to_create = []
#     total_amount = Decimal("0.00")

#     for item in cart.items:
#         product = item.products
        
#         if item.quantity > product.stock:
#             raise HTTPException(status_code = 400, detail=f"Недостаточно товара '{product.name}' на складе. Доступно: {product.stock}, в корзине: {item.quantity}")
        
#         product.stock -= item.quantity
        
#         item_price = Decimal(str(product.price))
#         total_amount += item_price * item.quantity

#         order_item = OrderItem(
#             product_id=item.product_id,
#             quantity=item.quantity,
#             price_at_time=item_price
#         )
#         order_items_to_create.append(order_item)

#     new_order = Order(
#         user_id=user_id,
#         total_amount=total_amount,
#         shipping_address=order_data.shipping_address,
#         contact_phone=order_data.contact_phone,
#         items=order_items_to_create
#     )
#     db.add(new_order)

#     await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
#     await db.commit()

#     final_order_query = await db.execute(select(Order).where(Order.id == new_order.id).options(joinedload(Order.items)))
#     completed_order = final_order_query.unique().scalar_one()

#     return  completed_order

# async def create_order(order_data: OrderCreate, user_id: int, db: AsyncSession):
    
#     now = func.now()

#     cart_query = await db.execute(select(Cart).where(Cart.user_id == user_id).options(joinedload(Cart.items).joinedload(CartItem.products)))
#     cart = cart_query.unique().scalar_one_or_none()

#     if not cart or not cart.items:
#         raise HTTPException(status_code=400, detail="Ваша корзина пуста. Невозможно оформить заказ.")

#     products_list = [item.products for item in cart.items if item.products]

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

#     order_items_to_create = []
#     total_amount = Decimal("0.00")

#     for item in cart.items:
#         product = item.products
        
#         if item.quantity > product.stock:
#             raise HTTPException(status_code=400, detail=f"Недостаточно товара '{product.name}' на складе. Доступно: {product.stock}, в корзине: {item.quantity}")
        
#         product.stock -= item.quantity
        
#         # Расчет лучшей скидки для текущего товара
#         product_parents = category_parents_map.get(product.category_id, [product.category_id])
#         max_discount_rub = Decimal("0.00")
#         base_price = Decimal(str(product.price))
        
#         for promo in active_promotions:
#             is_applicable = False
            
#             if promo.applicable_to == "all":
#                 is_applicable = True

#             elif promo.applicable_to == "product":
#                 bind_stmt = await db.execute(select(Product_promotion_association).where(Product_promotion_association.product_id == product.id,
#                                                                                          Product_promotion_association.promotion_id == promo.id))

#                 if bind_stmt.scalar_one_or_none():
#                     is_applicable = True

#             elif promo.applicable_to == "category":
#                 cat_bind_stmt = await db.execute(select(Category_promotion_association).where(Category_promotion_association.category_id.in_(product_parents),
#                                                                                               Category_promotion_association.promotion_id == promo.id))
                
#                 if cat_bind_stmt.scalar_one_or_none():
#                     is_applicable = True

#             if is_applicable:
#                 if promo.discount_type == "percentage":
#                     # Переводим процент в Decimal
#                     promo_val = Decimal(str(promo.discount_value))
#                     current_discount = base_price * (promo_val / Decimal("100.00"))

#                 else:
#                     current_discount = Decimal(str(promo.discount_value))
                
#                 if current_discount > max_discount_rub:
#                     max_discount_rub = current_discount

#         # Ограничиваем скидку базовой ценой и вычисляем цену со скидкой
#         final_discount = min(max_discount_rub, base_price)
#         final_price_at_time = base_price - final_discount
        
#         # Округляем до 2 знаков в Decimal
#         final_price_at_time = final_price_at_time.quantize(Decimal("0.01"))
        
#         total_amount += final_price_at_time * item.quantity

#         order_item = OrderItem(
#                                product_id=item.product_id,
#                                quantity=item.quantity,
#                                price_at_time=final_price_at_time 
#                             )
#         order_items_to_create.append(order_item)

#     new_order = Order(
#                       user_id=user_id,
#                       total_amount=total_amount.quantize(Decimal("0.01")),
#                       shipping_address=order_data.shipping_address,
#                       contact_phone=order_data.contact_phone,
#                       items=order_items_to_create
#                     )
    
#     db.add(new_order)

#     await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
#     await db.commit()

#     final_order_query = await db.execute(select(Order).where(Order.id == new_order.id).options(joinedload(Order.items)))
#     return final_order_query.unique().scalar_one() 