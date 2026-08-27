from datetime import datetime

from app.database import Base

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column, relationship
from sqlalchemy import String, DateTime, func, Boolean, Text, ForeignKey
from typing import Optional, List, Dict, Any

class Cart(Base):
    __tablename__ = "carts"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    users: Mapped["User"] = relationship(back_populates="carts")
    items: Mapped[list['CartItem']] = relationship(back_populates='carts', cascade='all, delete-orphan')

class CartItem(Base):
    __tablename__ = "cart_items"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    cart_id: Mapped[int] = mapped_column(ForeignKey("carts.id", ondelete='CASCADE'), nullable=False) 
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id")) 
    quantity: Mapped[int] = mapped_column(default=1, nullable=False)    
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    products: Mapped["Product"] = relationship(back_populates="cart_items")
    carts: Mapped['Cart'] = relationship(back_populates='items')
