# VentureBridge backend (FastAPI) - build context: ./backend
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DEFAULT_TIMEOUT=180 PIP_RETRIES=10
# Tesseract multithreading stalls badly when several documents are processed at once (NFR-P3)
ENV OMP_THREAD_LIMIT=1
RUN apt-get update && apt-get install -y --no-install-recommends \
      tesseract-ocr tesseract-ocr-eng poppler-utils libgl1 libglib2.0-0 \
      libpq5 curl postgresql-client \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --upgrade pip \
 && pip install -r requirements.txt \
 && if [ -f requirements-ml.txt ]; then pip install -r requirements-ml.txt; fi
COPY . .
RUN useradd --create-home --uid 1001 appuser \
 && mkdir -p /app/storage && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD curl -fsS http://localhost:8000/api/health || exit 1
# Migrate then serve; exec so uvicorn receives SIGTERM (graceful shutdown)
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*' --timeout-graceful-shutdown 20"]
