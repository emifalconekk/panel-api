from datetime import datetime
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from app.clima.cliente import ClimaOpenMeteo
from app.config import url_postgres, zona_por_defecto
from app.hoy.calcular import calcular_hoy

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
    return calcular_hoy(conexion, clima, ahora, *_coordenadas(lat, lon))


def _coordenadas(lat, lon):
    if (lat is None) != (lon is None):
        raise HTTPException(status_code=422, detail="lat y lon van juntas o ninguna")
    return zona_por_defecto() if lat is None else (lat, lon)
