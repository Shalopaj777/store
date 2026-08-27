import re
from pydantic import BaseModel, Field, field_validator, EmailStr
from datetime import datetime
from typing import Optional

PHONE_REGEX = re.compile(r"^(\+7|7|8)?[\s\-]?\(?[489][0-9]{2}\)?[\s\- ]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$")

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    phone: str

    @field_validator("phone")
    @classmethod
    def validate_phone_format(cls, value: str) -> str:
        clean_phone = value.strip()
        if not PHONE_REGEX.match(clean_phone):
            raise ValueError("Некорректный формат номера телефона. Используйте формат +79991112233 или 89991112233")
        return clean_phone

    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, password: str) -> str:
        if not re.search(r"\d", password):
            raise ValueError("Пароль должен содержать хотя бы одну цифру")
            
        if not re.search(r"[A-ZА-Я]", password):
            raise ValueError("Пароль должен содержать хотя бы одну заглавную букву")
            
        if not re.search(r"[a-zа-я]", password):
            raise ValueError("Пароль должен содержать хотя бы одну строчную букву")
            
        return password

class UserResponse(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    phone: str
    is_active: bool

    created_at: datetime

    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    first_name: Optional[str] 
    last_name: Optional[str] 
    phone: Optional[str]

    class Config:
        from_attributes = True

class PasswordChange(BaseModel):
    old_password: str 
    new_password: str 
    confirm_password: str

    @field_validator('new_password')
    @classmethod
    def validate_password_strength(cls, new_password: str) -> str:
        if not re.search(r"\d", new_password):
            raise ValueError("Пароль должен содержать хотя бы одну цифру")
            
        if not re.search(r"[A-ZА-Я]", new_password):
            raise ValueError("Пароль должен содержать хотя бы одну заглавную букву")
            
        if not re.search(r"[a-zа-я]", new_password):
            raise ValueError("Пароль должен содержать хотя бы одну строчную букву")
            
        return new_password