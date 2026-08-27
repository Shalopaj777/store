from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.address import Address
from app.models.user import User
from app.schemas.address import AddressCreate, AddressUpdate
from sqlalchemy import select, or_


async def create_address(db: AsyncSession, address_data: AddressCreate, user_id: int):
    
    query = await db.execute(select(User).where(User.id == user_id))
    user = query.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code = 404, detail="Пользователь не найден")

    db_address = Address(user_id=user_id,**address_data.model_dump())
    db.add(db_address)
    await db.commit()
    await db.refresh(db_address)

    return db_address

async def get_addresses(db: AsyncSession, skip: int = 0, limit: int = 100, sort_by: str | None = None, order: str = "asc", search: str | None = None):
    
    stmt = select(Address)
    
    if search:
        search_filter = f"%{search}%"
        stmt = stmt.where(or_(Address.country.ilike(search_filter),Address.city.ilike(search_filter),Address.street.ilike(search_filter),
                              Address.house.ilike(search_filter)))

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

async def get_address(db: AsyncSession, address_id: int):
    result = await db.execute(select(Address).where(Address.id == address_id))
    address = result.scalar_one_or_none()
    if not address:
        raise HTTPException(status_code = 404, detail = 'Адрес не найден')  
        
    await db.commit()
    await db.refresh(address)
    
    return address

async def update_address(db: AsyncSession, address_id: int, address_data: AddressUpdate):
    result = await db.execute(select(Address).where(Address.id == address_id))
    address = result.scalar_one_or_none()
    if not address:
        raise HTTPException(status_code = 404, detail = 'Адрес не найден')  

    update_data = address_data.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(address, key, value)
        
    await db.commit()
    await db.refresh(address)
    
    return address 

async def delete_address(address_id: int, db: AsyncSession):    
    result = await db.execute(select(Address).where(Address.id == address_id))
    address = result.scalar_one_or_none()
    if not address:
        raise HTTPException(status_code = 404, detail = 'Адрес не найден')
    
    await db.delete(address)
    await db.commit()