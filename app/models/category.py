from datetime import datetime

from app.database import Base

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column, relationship
from sqlalchemy import String, DateTime, func, Boolean, Text, ForeignKey, Table, Column, Integer
from typing import Optional, List, Dict, Any

class Category_promotion_association(Base):
    __tablename__ = "category_promotion"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categorys.id"))
    promotion_id: Mapped[int] = mapped_column(ForeignKey("promotions.id"))

class Category(Base):
    __tablename__ = "categorys"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categorys.id"), nullable=True) 
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    products: Mapped[list["Product"]] = relationship(back_populates="categorys")
    promotions: Mapped[list["Promotion"]] = relationship(secondary="category_promotion", back_populates="categorys")
   