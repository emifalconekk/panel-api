# panel-api

API del panel de entrenamiento: FastAPI, datos, cálculos y agente de IA.

## Qué demuestra

- **Datos y cálculos por código:** sincroniza Garmin a Postgres y calcula el veredicto del día, el ajuste de ritmo por calor (Open-Meteo) y el estado de cada sesión. La IA no calcula nada de eso.
- **Agente con LangGraph** (`app/ia/`): Gemini con 4 herramientas (`datos_de_hoy`, `actividad`, `buscar_en_notas`, `proponer_cambio`) y memoria por chat en Postgres.
- **RAG con búsqueda híbrida** (`app/rag/`): las notas de `documentos/` en fragmentos, buscadas por significado (embeddings en pgvector) y por palabras (full-text de Postgres), combinadas con RRF.
- **Guardrails:** citas `[n]` verificadas contra lo que se leyó, límite de herramientas por pregunta, nada de recetar gimnasio y sesiones pasadas de solo consulta.
- **Persona en el medio:** `proponer_cambio` frena el grafo (`interrupt`) hasta que se aprueba. Al aprobar, la sesión se crea y se agenda en Garmin, y recién ahí la IA confirma.
- **Observabilidad:** cada pregunta queda trazada en Langfuse, agrupada por chat.
- **Evaluación:** Ragas con 9 preguntas y sus respuestas esperadas (`evaluacion/`).

## Levantar el entorno

1. Copiá `.env.example` a `.env` y cambiá los valores (`openssl rand -hex 32` para `LANGFUSE_ENCRYPTION_KEY`).
2. `docker compose up -d`: Postgres con pgvector (`127.0.0.1:5433`) y Langfuse (`http://127.0.0.1:3000`).
3. `uv sync` y `uv run uvicorn app.main:app --reload`: la API en `http://127.0.0.1:8000`.

El Postgres del panel usa el puerto 5433 del host para no chocar con un Postgres local en el 5432.

## Sincronizar Garmin

Con la base arriba, trae los últimos 14 días de Garmin (sueño, HRV, Body Battery, pasos y actividades) a Postgres. Se puede repetir sin duplicar.

```
uv run --env-file .env python -m app.sincronizar --dias 14
```

## Controles

```
uv run --env-file .env pytest
uv run ruff check
uv run vulture
```

Sin la base, los tests del repositorio se saltan. En CI corren contra un Postgres de servicio.

## Mostrar cada pieza

| Pieza | Cómo verla |
|---|---|
| Grafo del agente | `uv run python -m app.ia.ver_grafo` imprime el Mermaid; se pega en https://mermaid.live |
| Una pregunta desde la terminal | `uv run --env-file .env python -m app.ia.probar "¿Cómo entreno hoy?"` |
| Trazas | `http://localhost:3000` → Sessions. Cada chat es una sesión: `general` o la fecha de la sesión |
| RAG | `uv run --env-file .env python -m app.rag.indexar` carga `documentos/` en la tabla `fragmentos` |
| Evaluación | `uv run --env-file .env python -m app.ia.evaluar` deja la tabla en `evaluacion/resultados.csv` |
