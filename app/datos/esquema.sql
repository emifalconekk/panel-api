CREATE TABLE IF NOT EXISTS metricas_diarias (
    fecha date PRIMARY KEY,
    sueno_seg integer,
    sueno_puntaje integer,
    hrv_noche integer,
    hrv_rango_bajo integer,
    hrv_rango_alto integer,
    hrv_estado text,
    pulso_reposo integer,
    bateria_al_despertar integer,
    bateria_actual integer,
    pasos integer,
    readiness integer,
    crudo jsonb NOT NULL,
    sincronizado_en timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS actividades (
    id bigint PRIMARY KEY,
    fecha date NOT NULL,
    inicio timestamp NOT NULL,
    nombre text NOT NULL,
    tipo text NOT NULL,
    distancia_km double precision,
    duracion_min double precision,
    ritmo text,
    fc_media integer,
    fc_max integer,
    crudo jsonb NOT NULL,
    sincronizado_en timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS actividades_fecha ON actividades (fecha);

-- En public y no en el schema de turno: así los tests (un schema por test) la comparten.
CREATE EXTENSION IF NOT EXISTS vector SCHEMA public;

CREATE TABLE IF NOT EXISTS fragmentos (
    id serial PRIMARY KEY,
    documento text NOT NULL,
    titulo text NOT NULL,
    texto text NOT NULL,
    embedding vector(768) NOT NULL,
    busqueda tsvector GENERATED ALWAYS AS (
        to_tsvector('spanish', titulo || ' ' || texto)
    ) STORED
);

CREATE INDEX IF NOT EXISTS fragmentos_embedding ON fragmentos
    USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS fragmentos_busqueda ON fragmentos USING gin (busqueda);

-- id = el del interrupt de LangGraph; chat_id = el thread_id donde quedó pausado el grafo.
CREATE TABLE IF NOT EXISTS propuestas (
    id text PRIMARY KEY,
    chat_id text NOT NULL,
    datos jsonb NOT NULL,
    estado text NOT NULL DEFAULT 'pendiente',
    creada_en timestamptz NOT NULL DEFAULT now()
);
