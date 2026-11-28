# Build the React app, then serve it and the API from one FastAPI container. (Not tested in the build environment.)
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt "psycopg[binary]"
# For real trained models also run: pip install -r requirements-ml.txt (CPU wheels: see that file)
COPY backend/ ./
COPY --from=web /web/dist /app/frontend/dist
ENV STATIC_DIR=/app/frontend/dist
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
