from datetime import timedelta

from app.clima.cliente import ErrorClima
from app.datos.repositorio import km_corridos_por_dia, leer_metricas
from app.hoy.armar import armar_hoy


def calcular_hoy(conexion, clima, ahora, latitud, longitud):
    fecha = ahora.date()
    lunes = fecha - timedelta(days=fecha.weekday())
    return armar_hoy(
        ahora=ahora,
        metricas=leer_metricas(conexion, fecha),
        km_por_dia=km_corridos_por_dia(conexion, lunes, fecha),
        horas_clima=_horas_de_clima(clima, latitud, longitud),
    )


def _horas_de_clima(clima, latitud, longitud):
    try:
        return clima.pronostico_por_hora(latitud, longitud)
    except ErrorClima:
        return None
