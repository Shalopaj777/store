import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

# Настраиваем локальный логер для этого модуля
logger = logging.getLogger("app.middleware.log_requests")

class ResponseTimeLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.perf_counter()
        
        # Передаем запрос к эндпоинту
        response = await call_next(request)
        
        process_time = time.perf_counter() - start_time
        
        # Логируем структурированную информацию
        logger.info(
            f"HTTP {request.method} {request.url.path} | "
            f"Status: {response.status_code} | "
            f"Duration: {process_time:.4f}s"
        )
        
        # Добавляем заголовок в ответ
        response.headers["X-Process-Time"] = f"{process_time:.4f}"
        return response