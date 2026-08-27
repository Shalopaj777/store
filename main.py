import time
import logging
from fastapi import FastAPI, HTTPException, Request, status
from contextlib import asynccontextmanager
from app.database import engine, Base
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.middleware import ResponseTimeLoggingMiddleware

from fastapi.middleware.cors import CORSMiddleware

from app.models import *
from app.api.v1 import (
    router_product, router_user, router_category, 
    router_cart, router_order, router_favorite, 
    router_review, router_promotion, router_address
)
from app.schemas import *

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

@asynccontextmanager
async def lifespan(app: FastAPI):
# Создание таблиц (временно, позже заменим на миграции)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(title="Online Shop API", lifespan=lifespan)

@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get("/health")
async def health():
    return {"status": "ok"}

app.add_middleware(ResponseTimeLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "status_code": exc.status_code,
        },
    )

# Словарь для перевода типичных ошибок Pydantic
RUSSIAN_MESSAGES = {
    "missing": "Это поле обязательно для заполнения.",
    "string_too_short": "Текст слишком короткий.",
    "string_too_long": "Текст слишком длинный.",
    "int_parsing": "Ожидалось целое число.",
    "value_error.number.not_gt": "Значение должно быть больше заданного.",
    "greater_than": "Значение должно быть больше 0.",
    "greater_than_equal": "Значение не может быть отрицательным.",
    "less_than_equal": "Значение должно быть меньше заданного."
}

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    translated_errors = []
    
    for error in exc.errors():
        # Получаем тип ошибки (например, 'missing' или 'string_too_short')
        error_type = error.get("type")
        
        # Ищем перевод или оставляем оригинальное сообщение
        message = RUSSIAN_MESSAGES.get(error_type, error.get("msg"))
        
        translated_errors.append({
            "field": " -> ".join(str(loc) for loc in error.get("loc") if loc != "body"),
            "message": message,
            "type": error_type
        })

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": translated_errors,
            "status_code": 422
        }
    )



app.include_router(router_product)
app.include_router(router_user)
app.include_router(router_category)
app.include_router(router_cart)
app.include_router(router_order)
app.include_router(router_favorite)
app.include_router(router_review)
app.include_router(router_promotion)
app.include_router(router_address)