# Bản public trên Render (kien-truc.md KT-02): một service, FastAPI phục vụ luôn bản build React.
# Máy dev không dùng file này (docker-compose.yml chỉ chạy PostgreSQL).

# 1. Dựng giao diện
FROM node:24-slim AS web
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# 2. Backend + bản build
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt
COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY backend/app ./app
COPY --from=web /src/frontend/dist /app/frontend/dist
# uploads/ chỉ dùng khi LUU_TRU=local (thử ảnh trên máy); Render dùng Supabase
RUN useradd --create-home --uid 10001 qlvc && mkdir uploads && chown qlvc uploads
USER qlvc
# Render miễn phí không có lệnh trước triển khai: chạy migration ngay lúc khởi động (góp ý Kiệt).
# --no-proxy-headers: IP khách do app tự lấy theo SO_PROXY (tra_cuu/router.py), không tin phần đầu X-Forwarded-For.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-proxy-headers"]
