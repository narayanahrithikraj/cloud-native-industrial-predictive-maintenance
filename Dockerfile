FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

# Install runtime dependencies only (API image does not need apache-beam)
COPY requirements.txt .
RUN pip install --no-cache-dir \
    fastapi>=0.110.0 \
    "uvicorn[standard]>=0.27.0" \
    pydantic>=2.6.0 \
    PyYAML>=6.0.1 \
    pandas>=2.1.0 \
    numpy>=1.26.0 \
    google-cloud-bigquery>=3.17.0 \
    google-cloud-aiplatform>=1.42.0

COPY configs/ ./configs/
COPY src/ ./src/

RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080

CMD ["sh", "-c", "uvicorn src.api.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
