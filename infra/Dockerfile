# LedgerPilot backend container.
#
# Build context is the REPOSITORY ROOT (it needs both backend/ and seed/):
#   docker build -f infra/Dockerfile -t ledgerpilot-backend .
#   docker run --rm -p 8000:8000 ledgerpilot-backend            # replay mode (no key)
#   docker run --rm -p 8000:8000 \
#       -e LEDGERPILOT_MODE=live -e DASHSCOPE_API_KEY=sk-... ledgerpilot-backend
#
# Health: curl http://localhost:8000/health  ->  {"status":"ok","mode":"replay"}

FROM python:3.12-slim

# Faster, quieter, no .pyc clutter.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LEDGERPILOT_MODE=replay \
    DASHSCOPE_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1

WORKDIR /app

# 1) Install dependencies first (better layer caching).
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install -r /app/backend/requirements.txt

# 2) Copy the application package and the seed data (replay fixtures + lookups).
#    config.py resolves SEED_DIR as REPO_ROOT/seed and BACKEND_DIR/var, so the
#    on-disk layout mirrors the repo: /app/backend/app + /app/seed.
COPY backend/app /app/backend/app
COPY seed /app/seed

# Runtime data dir (SQLite db, uploads) lives under backend/var.
RUN mkdir -p /app/backend/var/uploads

# The app imports as the top-level package `app`, run from inside backend/.
WORKDIR /app/backend
ENV PYTHONPATH=/app/backend

EXPOSE 8000

# Lightweight container healthcheck hitting the same /health endpoint.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0) if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else sys.exit(1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
