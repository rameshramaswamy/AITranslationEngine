#!/bin/bash
set -e

# Default to API if not set
ROLE=${ROLE:-api}

echo "Starting container with ROLE: $ROLE"

if [ "$ROLE" = "api" ]; then
    echo "Running Database Migrations..."
    # In prod, migrations might be a separate job, but safe to run here for now
    alembic upgrade head
    
    echo "Starting FastAPI Server..."
    exec uvicorn polyscribe_backend.apps.api.main:app --host 0.0.0.0 --port 8000

elif [ "$ROLE" = "worker" ]; then
    echo "Starting Celery Worker..."
    # Concurrency based on CPU cores available
    exec celery -A polyscribe_backend.libs.queue.celery_app worker --loglevel=info --concurrency=2

elif [ "$ROLE" = "beat" ]; then
    echo "Starting Celery Beat (Scheduler)..."
    exec celery -A polyscribe_backend.libs.queue.celery_app beat --loglevel=info

else
    echo "Unknown role: $ROLE"
    exit 1
fi