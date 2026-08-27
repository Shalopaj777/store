from datetime import datetime

from app.database import Base

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column, relationship
from sqlalchemy import String, DateTime, func, Boolean
from typing import Optional, List, Dict, Any



class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    first_name: Mapped[str] = mapped_column(String, nullable=False)
    last_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    carts: Mapped["Cart"] = relationship(back_populates="users")
    orders: Mapped[list["Order"]] = relationship(back_populates="users")
    favorites: Mapped[list["Favorite"]] = relationship(back_populates="users")
    reviews: Mapped[list["Review"]] = relationship(back_populates="users")
    addresses: Mapped[list["Address"]] = relationship(back_populates="users")