# panel-api

API del panel de entrenamiento: FastAPI, datos, cálculos y agente de IA.

## Levantar el entorno

1. Copiá `.env.example` a `.env` y cambiá los valores (`openssl rand -hex 32` para `LANGFUSE_ENCRYPTION_KEY`).
2. `docker compose up -d`: Postgres con pgvector (`127.0.0.1:5433`) y Langfuse (`http://127.0.0.1:3000`).
3. `uv sync` y `uv run uvicorn app.main:app --reload`: la API en `http://127.0.0.1:8000`.

El Postgres del panel usa el puerto 5433 del host para no chocar con un Postgres local en el 5432.

## Controles

```
uv run pytest
uv run ruff check
uv run vulture
```
