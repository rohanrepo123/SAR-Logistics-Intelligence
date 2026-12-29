FROM node:22-bookworm-slim AS build
WORKDIR /app/web
COPY web/package.json web/pnpm-lock.yaml ./
RUN npm install -g pnpm@11.25.0 && pnpm install --frozen-lockfile --ignore-scripts
COPY web/ ./
RUN pnpm build

FROM python:3.13-slim
WORKDIR /app
ENV SAR_HOSTED=1 SAR_DATA=/private/jobs PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt requirements-api.txt ./
RUN pip install --no-cache-dir -r requirements-api.txt
COPY api/ ./api/
COPY --from=build /app/web/dist/ ./web/dist/
RUN mkdir -p /app/.local && chown 10001:10001 /app/.local
USER 10001:10001
EXPOSE 8000
CMD ["sh","-c","exec python -m uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
