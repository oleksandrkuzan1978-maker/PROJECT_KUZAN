# ==========================================
# Base image
# ==========================================

FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Create an unprivileged user
RUN useradd --create-home appuser \
    && mkdir -p /app/logs \
    && chown appuser:appuser /app/logs

# Install application dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app:app", \
     "--host", "0.0.0.0", "--port", "8000"]


# ==========================================
# Application source code
# ==========================================

FROM scratch AS source

COPY app.py main.py ./

COPY database/ ./database/
COPY templates/ ./templates/
COPY ui/ ./ui/
COPY utils/ ./utils/

COPY docker/local_settings.py ./config/local_settings.py


# ==========================================
# Development image
# ==========================================

FROM base AS development

COPY requirements-dev.txt .

RUN pip install --no-cache-dir -r requirements-dev.txt

COPY --from=source / /app/

COPY tests/ ./tests/

USER appuser


# ==========================================
# Production image
# ==========================================

FROM base AS production

COPY --from=source / /app/

USER appuser
