from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from app.clima.cliente import ErrorClima
from app.clima.traduccion import HoraClima
from app.datos.repositorio import guardar_actividad, guardar_metricas
from app.hoy.rutas import obtener_ahora, obtener_clima, obtener_conexion
from app.main import app
from tests.filas import actividad, metricas

MIERCOLES = date(2026, 12, 9)


class ClimaFalso:
    def __init__(self):
        self.pedidos = []
        self.error = None

    def pronostico_por_hora(self, latitud, longitud):
        self.pedidos.append((latitud, longitud))
        if self.error:
            raise self.error
        return [HoraClima(f"{MIERCOLES}T15:00", 31.0, 31.0, 50, 0, 10.0, 5.0)]


@pytest.fixture
def clima_falso():
    return ClimaFalso()


@pytest.fixture
def cliente(conexion, clima_falso):
    app.dependency_overrides[obtener_conexion] = lambda: conexion
    app.dependency_overrides[obtener_clima] = lambda: clima_falso
    app.dependency_overrides[obtener_ahora] = lambda: datetime(2026, 12, 9, 10, 0)
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_hoy_devuelve_el_contrato(cliente):
    respuesta = cliente.get("/hoy")

    assert respuesta.status_code == 200
    assert set(respuesta.json()) == {
        "fecha", "estado", "veredicto", "sesion", "gimnasio", "semana", "clima",
    }  # fmt: skip
    assert respuesta.json()["fecha"] == "2026-12-09"


def test_usa_las_metricas_y_los_km_guardados(cliente, conexion):
    guardar_metricas(conexion, metricas(fecha=MIERCOLES, hrv_noche=64))
    guardar_actividad(conexion, actividad(1, MIERCOLES, km=9.0))

    cuerpo = cliente.get("/hoy").json()

    assert cuerpo["estado"]["hrv"] == 64
    assert {d["dia"]: d["estado"] for d in cuerpo["semana"]}["mié"] == "cumplida"


def test_sin_ubicacion_usa_la_zona_por_defecto(cliente, clima_falso, monkeypatch):
    monkeypatch.setenv("CLIMA_LATITUD", "-33.5")
    monkeypatch.setenv("CLIMA_LONGITUD", "-55.5")

    cliente.get("/hoy")

    assert clima_falso.pedidos == [(-33.5, -55.5)]


def test_usa_lat_y_lon_del_pedido(cliente, clima_falso):
    cliente.get("/hoy?lat=-34.6&lon=-58.4")

    assert clima_falso.pedidos == [(-34.6, -58.4)]


def test_con_calor_la_sesion_de_calidad_trae_ajuste(cliente):
    cuerpo = cliente.get("/hoy").json()

    assert cuerpo["sesion"]["ajuste"]["ritmoAjustado"] == "4:20"


@pytest.mark.parametrize("consulta", ["lat=-34.6", "lon=-58.4"])
def test_lat_sin_lon_o_al_reves_da_422(cliente, consulta):
    assert cliente.get(f"/hoy?{consulta}").status_code == 422


@pytest.mark.parametrize("consulta", ["lat=95&lon=0", "lat=0&lon=181"])
def test_coordenadas_fuera_de_rango_dan_422(cliente, consulta):
    assert cliente.get(f"/hoy?{consulta}").status_code == 422


def test_clima_caido_responde_200_con_clima_nulo(cliente, clima_falso):
    clima_falso.error = ErrorClima("sin red")

    respuesta = cliente.get("/hoy")

    assert respuesta.status_code == 200
    assert respuesta.json()["clima"] is None
    assert "ajuste" not in respuesta.json()["sesion"]


def test_sin_metricas_responde_200_sin_datos(cliente):
    respuesta = cliente.get("/hoy")

    assert respuesta.status_code == 200
    assert respuesta.json()["veredicto"]["nivel"] == "sin_datos"
