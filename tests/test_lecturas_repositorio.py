from datetime import date

from app.datos.repositorio import (
    guardar_actividad,
    guardar_metricas,
    km_corridos_por_dia,
    leer_metricas,
)

DIA = date(2026, 12, 4)


def metricas(**cambios):
    fila = {
        "fecha": DIA,
        "sueno_seg": 26700,
        "sueno_puntaje": 81,
        "hrv_noche": 58,
        "hrv_rango_bajo": 50,
        "hrv_rango_alto": 70,
        "hrv_estado": "BALANCED",
        "pulso_reposo": 48,
        "bateria_al_despertar": 82,
        "bateria_actual": 70,
        "pasos": 3420,
        "readiness": None,
        "crudo": {},
    }
    return {**fila, **cambios}


def actividad(id, fecha, tipo="running", km=5.0):
    return {
        "id": id,
        "fecha": fecha,
        "inicio": f"{fecha} 07:00:00",
        "nombre": "Salida",
        "tipo": tipo,
        "distancia_km": km,
        "duracion_min": 30.0,
        "ritmo": "5:30",
        "fc_media": 150,
        "fc_max": 170,
        "crudo": {},
    }


def test_lee_las_metricas_del_dia(conexion):
    guardar_metricas(conexion, metricas())

    fila = leer_metricas(conexion, DIA)

    assert fila["hrv_noche"] == 58
    assert fila["hrv_rango_bajo"] == 50
    assert fila["bateria_al_despertar"] == 82
    assert fila["readiness"] is None
    assert "crudo" not in fila


def test_dia_sin_metricas_devuelve_none(conexion):
    assert leer_metricas(conexion, DIA) is None


def test_suma_los_km_de_running_del_mismo_dia(conexion):
    guardar_actividad(conexion, actividad(1, DIA, "running", 5.0))
    guardar_actividad(conexion, actividad(2, DIA, "treadmill_running", 2.5))

    assert km_corridos_por_dia(conexion, DIA, DIA) == {DIA: 7.5}


def test_no_cuenta_caminatas_ni_otras_actividades(conexion):
    guardar_actividad(conexion, actividad(1, DIA, "walking", 3.0))
    guardar_actividad(conexion, actividad(2, DIA, "stair_climbing", None))

    assert km_corridos_por_dia(conexion, DIA, DIA) == {}


def test_respeta_el_rango_de_fechas(conexion):
    guardar_actividad(conexion, actividad(1, date(2026, 12, 3), km=4.0))
    guardar_actividad(conexion, actividad(2, date(2026, 12, 4), km=6.0))
    guardar_actividad(conexion, actividad(3, date(2026, 12, 6), km=8.0))

    assert km_corridos_por_dia(conexion, date(2026, 12, 4), date(2026, 12, 5)) == {DIA: 6.0}


def test_distancia_nula_suma_cero(conexion):
    guardar_actividad(conexion, actividad(1, DIA, km=None))

    assert km_corridos_por_dia(conexion, DIA, DIA) == {DIA: 0}
