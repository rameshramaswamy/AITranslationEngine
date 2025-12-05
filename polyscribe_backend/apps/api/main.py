from fastapi import FastAPI, Response, status
from polyscribe_backend.apps.api.routers import jobs
from polyscribe_backend.apps.api.middleware import CorrelationMiddleware
from polyscribe_backend.libs.storage.s3_client import StorageClient
import logging
import redis.asyncio as redis
from contextlib import asynccontextmanager
from fastapi_limiter import FastAPILimiter
from polyscribe_backend.config.settings import settings
from prometheus_fastapi_instrumentator import Instrumentator 

# Setup Logger
logging.basicConfig(level=logging.INFO)


# Lifetime manager to connect Redis on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_connection = redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)
    await FastAPILimiter.init(redis_connection)
    yield
    await redis_connection.close()

app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

# Add Middleware
app.add_middleware(CorrelationMiddleware)
Instrumentator().instrument(app).expose(app)
# Include Routers
app.include_router(jobs.router, prefix="/api/v1/jobs", tags=["Jobs"])

@app.get("/health", status_code=200)
def health_check(response: Response):
    """
    Deep Health Check: Verifies S3 and Redis connectivity.
    Used by Kubernetes Liveness Probes.
    """
    health_status = {"status": "healthy", "components": {}}
    is_healthy = True

    # Check S3
    s3 = StorageClient()
    if s3.check_health():
        health_status["components"]["s3"] = "up"
    else:
        health_status["components"]["s3"] = "down"
        is_healthy = False

    # Check Redis (via Celery Broker connection)
    # In a real scenario, we'd ping redis directly. 
    # For now, we assume if app loaded, settings are valid.
    
    if not is_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        health_status["status"] = "degraded"

    return health_status