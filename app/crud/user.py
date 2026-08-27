from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.address import Address
from app.schemas.user import UserCreate, UserResponse, UserUpdate, PasswordChange
from sqlalchemy import select, or_
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет, соответствует ли чистый пароль хэшу из базы данных."""
    return pwd_context.verify(plain_password, hashed_password)

async def create_user(user_data: UserCreate, db: AsyncSession):

    result = await db.execute(select(User).where(User.email == user_data.email))
    user_email = result.scalar_one_or_none()
    if user_email:
        raise HTTPException(status_code = 400, detail = 'Пользователь с данным Email уже зарегистрирован')

    hashed_password = get_password_hash(user_data.password)

    new_user = User(
        email=user_data.email,
        password_hash=hashed_password,
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        phone=user_data.phone
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user

async def get_all_users(db: AsyncSession, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "asc", search: str | None = None):
    
    stmt = select(User)
    
    if search:
        search_filter = f"%{search}%"
        stmt = stmt.where(or_(User.first_name.ilike(search_filter),User.last_name.ilike(search_filter),User.email.ilike(search_filter)))

    sort_column = getattr(User, sort_by, None)

    if sort_column is None:
            
        sort_column = User.id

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

async def get_user(db: AsyncSession, user_id: int):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code = 404, detail = 'Пользователь не найден')  
        
    await db.commit()
    await db.refresh(user)
    
    return user  

async def get_user_addresses(db: AsyncSession, user_id: int, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "desc"):

    stmt = select(Address).where(Address.user_id == user_id)
    
    sort_column = getattr(Address, sort_by, None)

    if sort_column is None:
            
        sort_column = Address.id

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

async def update_user(db: AsyncSession, user_id: int, user_data: UserUpdate):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code = 404, detail = 'Пользователь не найден')  

    update_data = user_data.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(user, key, value)
        
    await db.commit()
    await db.refresh(user)
    
    return user

async def delete_user(user_id: int, db: AsyncSession):    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code = 404, detail = 'Пользователь не найден')
    
    await db.delete(user)
    await db.commit()

async def change_user_password(db: AsyncSession, user_id: int, password_data: PasswordChange):
    
    if password_data.new_password != password_data.confirm_password:
        raise HTTPException(status_code = 400, detail="Новые пароли не совпадают")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code = 404, detail = 'Пользователь не найден')

    if not verify_password(password_data.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Неверный старый пароль")

    if password_data.old_password == password_data.new_password:
        raise HTTPException(status_code=400, detail="Новый пароль не должен совпадать со старым")

    user.password_hash = get_password_hash(password_data.new_password)
    
    await db.commit()
    await db.refresh(user)
    
    return {
        "status": "success",
        "message": "Пароль успешно обновлен"
        }