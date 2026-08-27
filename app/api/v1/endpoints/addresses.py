from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.crud import address as crud_address
from app.schemas.address import AddressCreate, AddressResponse, AddressUpdate

router = APIRouter(prefix="/address", tags=["Адреса"])

@router.post("/create", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
async def create_address(address_data: AddressCreate, user_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_address.create_address(db, address_data, user_id)
    
@router.get("/list")
async def get_addresses(skip: int = 0, limit: int = 100, sort_by: str = "user_id", order: str = "asc", search: str | None = None, db: AsyncSession = Depends(get_db)):
    return await crud_address.get_addresses(db, skip, limit, sort_by, order, search)

@router.get("/get/{address_id}", response_model=AddressResponse)
async def get_address(address_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_address.get_address(db, address_id) 
           
@router.patch("/update/{address_id}", response_model=AddressResponse)
async def update_address(address_id: int, address_data: AddressUpdate, db: AsyncSession = Depends(get_db)):
    return await crud_address.update_address(db, address_id, address_data)
        
@router.delete("/delete/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_address(address_id: int, db: AsyncSession = Depends(get_db)):
    return await crud_address.delete_address(address_id, db)
        