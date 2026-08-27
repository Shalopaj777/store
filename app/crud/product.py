from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.product import Product, Product_promotion_association
from app.models.category import Category, Category_promotion_association
from app.models.promotion import Promotion
from app.models.review import Review
from app.schemas.product import ProductCreate, ProductUpdate
from sqlalchemy import select, case, func, or_, and_
from sqlalchemy.orm.attributes import set_committed_value
from datetime import datetime

def calculate_best_discount(price: float, promotions: list) -> float:
    
    if not promotions:
        return 0.0 # Если акций нет — скидка 0 рублей
    
    max_discount = 0.0
    
    # Проходимся циклом по акциям и находим выгоду:
    for promo in promotions:
        if promo.discount_type == "percentage":
            
            # Расчёт процента от цены:
            discount = price * (float(promo.discount_value) / 100.0)
        
        else:
            # Фиксированная скидка в рублях:
            discount = float(promo.discount_value)
    
        # Ищем самую большую скидку:
        if discount > max_discount:
            max_discount = discount

    # Ограничиваем скидку (не больше цены) и округляем до копеек:
    return round(min(max_discount, price), 2)

async def get_active_promotions_for_product(db: AsyncSession, product_id: int) -> list[Promotion]:
    now = datetime.utcnow()
    
    product_stmt = select(Product).where(Product.id == product_id)
    product_res = await db.execute(product_stmt)
    product = product_res.scalar_one_or_none()
    
    if not product or not product.category_id:
        category_ids = []
    else:
        category_ids = await get_category_with_parents(db, product.category_id)
    
    stmt = (
        select(Promotion)
        .where(
            Promotion.is_active == True,
            Promotion.start_date <= now,
            Promotion.end_date >= now,
            or_(
                Promotion.applicable_to == "all",
                Promotion.products.any(id=product_id),
                Promotion.categorys.any(Category.id.in_(category_ids))
            )
        )
    )
    
    result = await db.execute(stmt)
    return list(result.scalars().all())

async def get_category_with_parents(db: AsyncSession, category_id: int) -> list[int]:
    """Возвращает список ID самой категории и всех её родителей (снизу вверх) за ОДИН запрос"""
    if not category_id:
        return []

    # 1. Базовая часть рекурсии: стартуем с текущей категории
    category_cte = (select(Category.id, Category.parent_id).where(Category.id == category_id).cte(name="category_tree", recursive=True))

    # 2. Рекурсивная часть: шагаем вверх к parent_id
    category_cte = category_cte.union_all(select(Category.id, Category.parent_id).join(category_cte, Category.id == category_cte.c.parent_id))

    # 3. Выполняем один запрос и забираем только ID
    stmt = select(category_cte.c.id)
    result = await db.execute(stmt)
    
    return list(result.scalars().all())

async def get_promotions_for_product_ids(db: AsyncSession, product_ids: list[int]) -> dict[int, list[Promotion]]:
    """
    Запрашивает акции для списка товаров за 1 запрос к БД.
    Возвращает словарь {product_id: [Promotion, ...]} для прямой интеграции с enrich_.
    """
    if not product_ids:
        return {}

    now = datetime.utcnow()

    cat_anchor = select(Category.id.label("sub_id"), Category.id.label("parent_id"))

    category_cte = cat_anchor.cte(name="batch_cat_up", recursive=True)

    cat_recursive = select(category_cte.c.sub_id, Category.parent_id.label("parent_id")).join(
        Category, category_cte.c.parent_id == Category.id
    ).where(Category.parent_id.is_not(None))
    category_hierarchy = category_cte.union_all(cat_recursive)

    stmt = (
        select(Product.id.label("product_id"), Promotion)
        .join(Promotion, and_(
            Promotion.is_active == True,
            Promotion.start_date <= now,
            Promotion.end_date >= now,
            or_(
                Promotion.applicable_to == "all",
                Promotion.products.any(id=Product.id),
                Promotion.categorys.any(Category.id.in_(
                    select(category_hierarchy.c.parent_id).where(category_hierarchy.c.sub_id == Product.category_id)
                ))
            )
        ))
        .where(Product.id.in_(product_ids))
    )

    result = await db.execute(stmt)
    
    promotions_map = {p_id: [] for p_id in product_ids}
    
    for row in result.all():
        p_id = row.product_id
        promo = row.Promotion

        if promo not in promotions_map[p_id]:
            promotions_map[p_id].append(promo)
            
    return promotions_map

async def enrich_products_with_discounts(products: list[Product], db: AsyncSession) -> list[Product]:
    if not products:
        return []

    # 1. Собираем список ID всех товаров, которые лежат в корзине/избранном:
    product_ids = [p.id for p in products]

    # 2. Одним быстрым запросом достаем карту акций (теперь возвращается словарь!):
    promotions_map = await get_promotions_for_product_ids(db, product_ids)

    # 3. Бежим в одном простом цикле и рассчитываем итоговую цену для каждого товара:
    for product in products:
        # Достаем список акций из карты за O(1)
        product_promos = promotions_map.get(product.id, [])
        
        # Используем вашу чистую функцию расчета скидки:
        discount = calculate_best_discount(product.price, product_promos)
        
        # Безопасно записываем в __dict__, FastAPI корректно сериализует ответ
        product.__dict__["discount"] = discount
        product.__dict__["final_price"] = round(float(product.price) - discount, 2)

    return products

async def create_product(db: AsyncSession, product_data: ProductCreate):
    db_product = Product(**product_data.model_dump())
    db.add(db_product)
    await db.commit()
    await db.refresh(db_product)

    return db_product

async def get_product(db: AsyncSession, product_id: int):
    stmt = select(Product, Product.average_rating.label("sql_average_rating")).where(Product.id == product_id)
    result = await db.execute(stmt)
    mapping = result.mappings().first()
    
    if not mapping:
        return None 
        
    product = mapping["Product"]
    average_rating = mapping["sql_average_rating"]

    promotions = await get_active_promotions_for_product(db, product_id)

    discount = calculate_best_discount(product.price, promotions)
    final_price = round(float(product.price) - discount, 2)

    product.__dict__["average_rating"] = average_rating
    product.__dict__["discount"] = discount
    product.__dict__["final_price"] = final_price
    product.__dict__["applied_promotions"] = [
        promo for promo in promotions 
        if abs(calculate_best_discount(product.price, [promo]) - discount) < 0.01
    ]

    return product

async def get_products(db: AsyncSession, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "asc",
                                         category_id: int | None=None, search: str | None = None, price_min: float | None = None, 
                                         price_max: float | None = None, in_stock: bool | None = None):
    
    now = func.now()

    cat_anchor = select(Category.id.label("sub_id"), Category.id.label("parent_id"))
    category_cte = cat_anchor.cte(name="category_hierarchy", recursive=True)
    
    cat_recursive = select(category_cte.c.sub_id, Category.parent_id.label("parent_id")).join(
        Category, category_cte.c.parent_id == Category.id
    ).where(Category.parent_id.is_not(None))
    
    category_hierarchy = category_cte.union_all(cat_recursive)

    # 2. ПОДЗАПРОС: Собираем ВСЕ подходящие рублевые скидки для текущего товара
    # ВАЖНО: Тут мы НЕ пишем func.max, чтобы не сломать группировку основного запроса
    single_promo_discount_in_rubles = (select(case((Promotion.discount_type == "percentage", Product.price * (Promotion.discount_value / 100.0)),
                else_=Promotion.discount_value
            ).label("promo_val")  # <--- ДОБАВИЛИ ИМЯ КОЛОНКИ
        )
        .outerjoin(
            Product_promotion_association, 
            Promotion.id == Product_promotion_association.promotion_id
        )
        .outerjoin(
            Category_promotion_association, 
            Promotion.id == Category_promotion_association.promotion_id
        )
        .where(
            Promotion.is_active == True,
            Promotion.start_date <= now,
            Promotion.end_date >= now,
            or_(
                Product_promotion_association.product_id == Product.id,
                Promotion.applicable_to == "all",
                Category_promotion_association.category_id.in_(
                    select(category_hierarchy.c.parent_id).where(category_hierarchy.c.sub_id == Product.category_id)
                )
            )
        )
        .correlate(Product)
    )

    # 3. ВЫНОСИМ МАКСИМУМ В СКАЛЯРНЫЙ ПОДЗАПРОС ДЛЯ КАЖДОЙ СТРОКИ ТОВАРА
    # Теперь мы безопасно обращаемся к .c.promo_val
    subq = single_promo_discount_in_rubles.subquery()
    discount_expr = func.coalesce(
        select(func.max(subq.c.promo_val)).scalar_subquery(), 
        0.0
    )
    
    # Безопасная скидка и финальная цена
    safe_discount_expr = func.round(
        case((discount_expr > Product.price, Product.price), else_=discount_expr), 2
    )
    final_price_expr = func.round(Product.price - safe_discount_expr, 2)

    # 4. ОСНОВНОЙ ЗАПРОС К КАТАЛОГУ (Теперь СУБД вернет нормальный список товаров)
    stmt = select(
        Product,
        Product.average_rating.label("sql_average_rating"),
        safe_discount_expr.label("sql_discount"),
        final_price_expr.label("sql_final_price")
    )

    if category_id:        
        stmt = stmt.where(Product.category_id == category_id)

    if search:
        search_filter = f"%{search}%"
        stmt = stmt.where(or_(Product.name.ilike(search_filter),Product.description.ilike(search_filter)))

    if price_min:
        stmt = stmt.where(final_price_expr >= price_min)

    if price_max:
        stmt = stmt.where(final_price_expr <= price_max)

    if in_stock:
        stmt = stmt.where(Product.stock > 0)

    if sort_by == "final_price":
        sort_column = final_price_expr

    elif sort_by == "discount":
        sort_column = safe_discount_expr

    elif sort_by == "average_rating":
        sort_column = Product.average_rating

    else:
        sort_column = getattr(Product, sort_by, None)

        if sort_column is None:
            
            sort_column = Product.id

    if order == "desc":
        stmt = stmt.order_by(sort_column.desc())
    else:
        stmt = stmt.order_by(sort_column.asc())

    if skip:
        stmt = stmt.offset(skip)
        
    if limit:
        stmt = stmt.limit(limit)

    # 5. ВЫПОЛНЕНИЕ ЗАПРОСА ЧЕРЕЗ MAPPINGS
    result = await db.execute(stmt)
    products = []
    
    for mapping in result.mappings().all():
        product = mapping["Product"]
        
        product.__dict__["average_rating"] = mapping["sql_average_rating"]
        product.__dict__["discount"] = mapping["sql_discount"]
        product.__dict__["final_price"] = mapping["sql_final_price"]
        
        products.append(product)

    return products

async def update_product(db: AsyncSession, product_id: int, product_data: ProductUpdate):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code = 404, detail = 'Продукт не найден')  

    update_data = product_data.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(product, key, value)
        
    await db.commit()
    await db.refresh(product)
    
    return product    

async def delete_product(db: AsyncSession, product_id: int):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code = 404, detail = 'Продукт не найден')

    await db.delete(product)
    await db.commit()

async def get_product_reviews(db: AsyncSession, product_id: int, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "desc"):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(status_code = 404, detail = 'Продукт не найден')
        
    stmt = select(Review).where(Review.product_id == product_id)
    
    sort_column = getattr(Review, sort_by, Review.id)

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