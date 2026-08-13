# AMBR backend — production image.
# Multi-stage: a slim runtime with only what uvicorn needs. The kernel itself is
# pure standard library; dependencies are the HTTP gateway + validation.
FROM python:3.13-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    AMBR_ENV=production

WORKDIR /app

# Install dependencies first for layer caching.
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install -r /app/backend/requirements.txt

# Copy the application.
COPY backend /app/backend

# Run as a non-root user (security hardening).
RUN useradd --create-home --uid 10001 ambr && chown -R ambr:ambr /app
USER ambr

EXPOSE 8000

# Kubernetes probes hit /healthz (liveness) and /api/v1/ready (readiness).
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/healthz').status==200 else 1)"

# Gunicorn-managed uvicorn workers in production; scale workers per CPU.
CMD ["uvicorn", "backend.api.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
