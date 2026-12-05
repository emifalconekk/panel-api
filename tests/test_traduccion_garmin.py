import json
from datetime import date
from pathlib import Path

from app.garmin.traduccion import fila_de_actividad, fila_de_metricas

FIXTURES = Path(__file__).parent / "fixtures" / "garmin"
DIA = date(2026, 12, 4)


def fixture(nombre):
    return json.loads((FIXTURES / f"{nombre}.json").read_text(encoding="utf-8"))


def metricas_de_ayer(**cambios):
    datos = {
        "sueno": fixture("sueno"),
        "hrv": fixture("hrv"),
        "resumen": fixture("resumen_diario"),
        "readiness": fixture("readiness_vacio"),
    }
    return fila_de_metricas(DIA, **{**datos, **cambios})


def test_las_metricas_del_dia_salen_de_las_cuatro_respuestas():
    fila = metricas_de_ayer()

    assert fila["fecha"] == DIA
    assert fila["sueno_seg"] == 24660
    assert fila["sueno_puntaje"] == 78
    assert fila["hrv_noche"] == 82
    assert (fila["hrv_rango_bajo"], fila["hrv_rango_alto"]) == (71, 93)
    assert fila["hrv_estado"] == "BALANCED"
    assert fila["pulso_reposo"] == 48
    assert fila["bateria_al_despertar"] == 89
    assert fila["bateria_actual"] == 29
    assert fila["pasos"] == 5585


def test_guarda_las_respuestas_completas_como_crudo():
    fila = metricas_de_ayer()

    assert fila["crudo"]["sueno"] == fixture("sueno")
    assert fila["crudo"]["readiness"] == []


def test_readiness_vacio_es_sin_dato_y_no_un_error():
    assert metricas_de_ayer()["readiness"] is None


def test_readiness_con_dato_toma_el_puntaje_del_primer_registro():
    fila = metricas_de_ayer(readiness=[{"score": 64}])

    assert fila["readiness"] == 64


def test_un_dia_sin_datos_da_todo_none_en_vez_de_fallar():
    fila = fila_de_metricas(DIA, sueno={}, hrv={}, resumen={}, readiness=[])

    sin_dato = [valor for clave, valor in fila.items() if clave not in ("fecha", "crudo")]
    assert all(valor is None for valor in sin_dato)


def test_una_actividad_se_traduce_a_su_fila():
    carrera = fixture("actividades")[0]

    fila = fila_de_actividad(carrera)

    assert fila == {
        "id": carrera["activityId"],
        "fecha": date(2026, 12, 3),
        "inicio": "2026-12-03 22:44:13",
        "nombre": "Cinta suave 30min - Jueves",
        "tipo": "treadmill_running",
        "distancia_km": 4.5,
        "duracion_min": 35,
        "ritmo": "7:47/km",
        "fc_media": 140,
        "fc_max": 156,
        "crudo": carrera,
    }
