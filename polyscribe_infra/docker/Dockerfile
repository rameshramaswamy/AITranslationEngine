# ==========================================
# STAGE 1: Builder (Compile dependencies)
# ==========================================
FROM python:3.10-slim as builder

WORKDIR /app

# Install system build deps (needed for psycopg2, cryptography, etc)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    gcc \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements from all phases
COPY requirements.txt .
COPY polyscribe_persistence/requirements.txt requirements_db.txt
COPY polyscribe_infra/requirements_infra.txt requirements_sec.txt

# Install Python deps into a virtual env to keep them isolated
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install combined requirements
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -r requirements_db.txt \
    && pip install --no-cache-dir -r requirements_sec.txt

# ==========================================
# STAGE 2: Runtime (Slim production image)
# ==========================================
FROM python:3.10-slim

WORKDIR /app

# Install runtime system libs (libmagic for file type validation, libpq for postgres)
RUN apt-get update && apt-get install -y \
    libpq5 \
    libmagic1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual env from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Set Python path to find our modules
ENV PYTHONPATH="/app"

# Copy Application Code (All Phases)
COPY polyscribe_engine /app/polyscribe_engine
COPY polyscribe_backend /app/polyscribe_backend
COPY polyscribe_persistence /app/polyscribe_persistence
COPY polyscribe_infra /app/polyscribe_infra

# Copy Entrypoint Script
COPY polyscribe_infra/docker/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Create non-root user for security
RUN useradd -m appuser && chown -R appuser /app
USER appuser

# Expose ports (8000 for API)
EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]