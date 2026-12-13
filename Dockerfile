FROM python:3.13-slim AS base

# Python runtime settings
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Application working directory
WORKDIR /app

# Install application dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY app.py main.py ./

COPY database/ ./database/
COPY templates/ ./templates/
COPY ui/ ./ui/
COPY utils/ ./utils/

# Use Docker-specific database settings
COPY docker/local_settings.py ./config/local_settings.py

# Create an unprivileged application user
RUN useradd --create-home appuser \
    && mkdir -p /app/logs \
    && chown -R appuser:appuser /app/logs

# Application port
EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app:app", \
     "--host", "0.0.0.0", "--port", "8000"]


# Development and testing image
FROM base AS development

COPY requirements-dev.txt .

RUN pip install --no-cache-dir -r requirements-dev.txt

COPY tests/ ./tests/

USER appuser


# Production image
FROM base AS production

USER appuser
