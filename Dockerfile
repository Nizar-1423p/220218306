# One image: React build + FastAPI. Build context = repository root.
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=8000
WORKDIR /app
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/* \
 && groupadd -r appgroup && useradd -r -g appgroup -u 10001 appuser
COPY backend/requirements.txt .
RUN pip install -r requirements.txt \
 && pip uninstall -y pip
COPY backend/ .
COPY --from=web /web/dist ./static
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c \
  "import os, urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ.get(\"PORT\", \"8000\")}/healthz')"
CMD ["python", "-m", "app.start"]