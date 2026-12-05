from datetime import datetime, timedelta
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from app.clima.cliente import ClimaOpenMeteo, ErrorClima
from app.config import url_postgres, zona_por_defecto
from app.datos.repositorio import km_corridos_por_dia, leer_metricas
from app.hoy.armar import armar_hoy

router = APIRouter()


def obtener_conexion():
    with psycopg.connect(url_postgres(), autocommit=True) as conexion:
        yield conexion


def obtener_clima():
    return ClimaOpenMeteo()


def obtener_ahora():
    # Hora local del servidor: todo corre local para la demo (ver notas/decisiones.md).
    return datetime.now()


@router.get("/hoy")
def hoy(
    conexion: Annotated[psycopg.Connection, Depends(obtener_conexion)],
    clima: Annotated[ClimaOpenMeteo, Depends(obtener_clima)],
    ahora: Annotated[datetime, Depends(obtener_ahora)],
    lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
    lon: Annotated[float | None, Query(ge=-180, le=180)] = None,
):
    latitud, longitud = _coordenadas(lat, lon)
    fecha = ahora.date()
    lunes = fecha - timedelta(days=fecha.weekday())
    return armar_hoy(
        ahora=ahora,
        metricas=leer_metricas(conexion, fecha),
        km_por_dia=km_corridos_por_dia(conexion, lunes, fecha),
        horas_clima=_horas_de_clima(clima, latitud, longitud),
    )


def _coordenadas(lat, lon):
    if (lat is None) != (lon is None):
        raise HTTPException(status_code=422, detail="lat y lon van juntas o ninguna")
    return zona_por_defecto() if lat is None else (lat, lon)


def _horas_de_clima(clima, latitud, longitud):
    try:
        return clima.pronostico_por_hora(latitud, longitud)
    except ErrorClima:
        return None
