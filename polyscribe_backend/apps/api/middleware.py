import time
import uuid
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("api_access")

class CorrelationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        process_time = (time.time() - start_time) * 1000
        
        # Inject ID into response header
        response.headers["X-Correlation-ID"] = request_id
        
        # Structured Log
        log_data = {
            "correlation_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": round(process_time, 2),
            "client_ip": request.client.host
        }
        
        # Filter out health checks to reduce noise
        if request.url.path != "/health":
            logger.info(f"Request Processed: {log_data}")
            
        return response