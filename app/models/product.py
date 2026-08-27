from datetime import datetime

from app.database import Base
from sqlalchemy.ext.hybrid import hybrid_property

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column, relationship
from sqlalchemy import String, DateTime, func, ForeignKey, Table, Integer, Column, select, case, or_

from .review import Review
from .category import Category, Category_promotion_association
from .promotion import Promotion

class Product_promotion_association(Base):
    __tablename__ = "product_promotion"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    promotion_id: Mapped[int] = mapped_column(ForeignKey("promotions.id"))

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(String(600), nullable=False)
    price: Mapped[float] = mapped_column(default=0.0, nullable=False)
    stock: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    category_id: Mapped[int] = mapped_column(ForeignKey("categorys.id", ondelete="RESTRICT"))

    categorys: Mapped["Category"] = relationship(back_populates="products")
    cart_items: Mapped[list["CartItem"]] = relationship(back_populates="products")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="products") 
    favorites: Mapped[list["Favorite"]] = relationship(back_populates="products")
    reviews: Mapped[list["Review"]] = relationship(back_populates="products")

    promotions: Mapped[list["Promotion"]] = relationship(secondary="product_promotion", back_populates="products")


    

    @hybrid_property
    def average_rating(self) -> float:
        if not self.reviews:
            return 0.0
        return round(sum(r.rating for r in self.reviews) / len(self.reviews), 2)

    # Позволяет использовать average_rating внутри запросов select(), фильтраций и сортировок sort_by
    @average_rating.inplace.expression
    @classmethod
    def _average_rating_expression(cls):
        return (select(func.coalesce(func.round(func.avg(Review.rating), 2), 0.0))
            .where(Review.product_id == cls.id).correlate(cls).as_scalar())

    @hybrid_property
    def discount(self) -> float:
        return self.active_discount_value

    @discount.inplace.expression
    @classmethod
    def _discount_expression(cls):
        # Оставляем заглушку, так как всю математику мы теперь делаем в CRUD
        return func.coalesce(cls.price * 0, 0.0)

    @hybrid_property
    def final_price(self) -> float:
        return max(self.price - self.discount, 0.0)

    @final_price.inplace.expression
    @classmethod
    def _final_price_expression(cls):
        return cls.price
