import uuid

import psycopg
import pytest

from app.config import url_postgres
from app.datos.repositorio import crear_tablas


@pytest.fixture
def conexion():
    """Cada test trabaja en un schema propio: nunca toca las tablas reales."""
    try:
        url = url_postgres()
    except KeyError:
        pytest.skip("Sin DATABASE_URL ni POSTGRES_*: use `uv run --env-file .env pytest`")
    schema = f"test_{uuid.uuid4().hex}"
    with psycopg.connect(url, autocommit=True) as conexion:
        conexion.execute(f"CREATE SCHEMA {schema}")
        # public al final: ahí vive pgvector (el tipo vector y sus operadores).
        conexion.execute(f"SET search_path TO {schema}, public")
        crear_tablas(conexion)
        yield conexion
        conexion.execute(f"DROP SCHEMA {schema} CASCADE")
