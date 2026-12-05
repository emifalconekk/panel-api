import json
import uuid
from datetime import date
from pathlib import Path

import psycopg
import pytest

from app.config import url_postgres
from app.datos.repositorio import crear_tablas, guardar_actividad, guardar_metricas
from app.garmin.traduccion import fila_de_actividad, fila_de_metricas

FIXTURES = Path(__file__).parent / "fixtures" / "garmin"
DIA = date(2026, 12, 4)


def fixture(nombre):
    return json.loads((FIXTURES / f"{nombre}.json").read_text(encoding="utf-8"))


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
        conexion.execute(f"SET search_path TO {schema}")
        crear_tablas(conexion)
        yield conexion
        conexion.execute(f"DROP SCHEMA {schema} CASCADE")


def metricas(**cambios):
    fila = fila_de_metricas(
        DIA,
        sueno=fixture("sueno"),
        hrv=fixture("hrv"),
        resumen=fixture("resumen_diario"),
        readiness=fixture("readiness_vacio"),
    )
    return {**fila, **cambios}


def test_guarda_las_metricas_del_dia(conexion):
    guardar_metricas(conexion, metricas())

    fila = conexion.execute(
        "SELECT fecha, hrv_noche, bateria_al_despertar, readiness, crudo -> 'readiness' "
        "FROM metricas_diarias"
    ).fetchall()
    assert fila == [(DIA, 82, 89, None, [])]


def test_guardar_el_mismo_dia_dos_veces_actualiza_en_vez_de_duplicar(conexion):
    guardar_metricas(conexion, metricas(pasos=1000))
    guardar_metricas(conexion, metricas(pasos=5585))

    assert conexion.execute("SELECT pasos FROM metricas_diarias").fetchall() == [(5585,)]


def test_guarda_la_actividad_y_la_actualiza_si_se_repite(conexion):
    carrera = fila_de_actividad(fixture("actividades")[0])

    guardar_actividad(conexion, carrera)
    guardar_actividad(conexion, {**carrera, "nombre": "Cinta suave"})

    filas = conexion.execute("SELECT id, fecha, distancia_km, nombre FROM actividades").fetchall()
    assert filas == [(carrera["id"], date(2026, 12, 3), 4.5, "Cinta suave")]


def test_crear_las_tablas_dos_veces_no_falla(conexion):
    crear_tablas(conexion)
