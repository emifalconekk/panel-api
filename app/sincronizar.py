import argparse
import os
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import partial
from types import SimpleNamespace

import psycopg

from app.config import url_postgres
from app.datos import repositorio
from app.garmin.cliente import ClienteGarmin, ErrorGarmin
from app.garmin.traduccion import fila_de_actividad, fila_de_metricas

DIAS_POR_DEFECTO = 14


@dataclass
class Resultado:
    dias_guardados: int = 0
    actividades_guardadas: int = 0
    dias_con_error: list = field(default_factory=list)


def dias_a_sincronizar(hoy, dias):
    return [hoy - timedelta(days=atras) for atras in range(dias - 1, -1, -1)]


def sincronizar(cliente, destino, hoy, dias):
    fechas = dias_a_sincronizar(hoy, dias)
    resultado = Resultado()
    for fecha in fechas:
        try:
            destino.guardar_metricas(_metricas_del_dia(cliente, fecha))
        except ErrorGarmin:
            resultado.dias_con_error.append(fecha)
        else:
            resultado.dias_guardados += 1
    resultado.actividades_guardadas = _guardar_actividades(cliente, destino, fechas)
    return resultado


def _metricas_del_dia(cliente, fecha):
    argumentos = {"date": fecha.isoformat()}
    return fila_de_metricas(
        fecha,
        sueno=cliente.llamar("get_sleep_data", argumentos),
        hrv=cliente.llamar("get_hrv_data", argumentos),
        resumen=cliente.llamar("get_daily_summary", argumentos),
        readiness=cliente.llamar("get_training_readiness", argumentos),
    )


def _guardar_actividades(cliente, destino, fechas):
    rango = {"startDate": fechas[0].isoformat(), "endDate": fechas[-1].isoformat()}
    actividades = cliente.llamar("get_activities_by_date", rango)
    for actividad in actividades:
        destino.guardar_actividad(fila_de_actividad(actividad))
    return len(actividades)


def main():
    analizador = argparse.ArgumentParser(description="Sincroniza Garmin a Postgres")
    analizador.add_argument("--dias", type=int, default=DIAS_POR_DEFECTO)
    argumentos = analizador.parse_args()

    cliente = ClienteGarmin(os.environ["GARMIN_WORKER_URL"], os.environ["GARMIN_WORKER_KEY"])
    with psycopg.connect(url_postgres(), autocommit=True) as conexion:
        repositorio.crear_tablas(conexion)
        destino = SimpleNamespace(
            guardar_metricas=partial(repositorio.guardar_metricas, conexion),
            guardar_actividad=partial(repositorio.guardar_actividad, conexion),
        )
        resultado = sincronizar(cliente, destino, date.today(), argumentos.dias)

    print(f"Días guardados: {resultado.dias_guardados}")
    print(f"Actividades guardadas: {resultado.actividades_guardadas}")
    if resultado.dias_con_error:
        print("Días con error:", ", ".join(map(str, resultado.dias_con_error)))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
