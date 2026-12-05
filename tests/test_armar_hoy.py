from datetime import date, datetime

from app.clima.traduccion import HoraClima
from app.hoy.armar import armar_hoy

LUNES = datetime(2026, 12, 7, 10, 0)
MIERCOLES = datetime(2026, 12, 9, 10, 0)
SABADO = datetime(2026, 12, 12, 10, 0)
DOMINGO = datetime(2026, 12, 6, 10, 0)


def metricas_buenas():
    return {
        "sueno_seg": 26700,
        "sueno_puntaje": 81,
        "hrv_noche": 58,
        "hrv_rango_bajo": 50,
        "hrv_rango_alto": 70,
        "bateria_al_despertar": 82,
        "readiness": None,
        "pasos": 3420,
    }


def clima(ahora, sensacion):
    hora = HoraClima(
        hora=f"{ahora.date()}T15:00",
        temperatura=sensacion,
        sensacion=sensacion,
        humedad=50,
        prob_lluvia=0,
        viento=10.0,
        uv=5.0,
    )
    return [hora]


def hoy(ahora, *, metricas=None, km=None, sensacion=14):
    return armar_hoy(
        ahora=ahora,
        metricas=metricas_buenas() if metricas is None else metricas,
        km_por_dia=km or {},
        horas_clima=clima(ahora, sensacion) if sensacion is not None else None,
    )


def test_miercoles_con_calor_ajusta_el_ritmo():
    respuesta = hoy(MIERCOLES, sensacion=30)

    assert respuesta["sesion"]["titulo"] == "Series 6×800 m"
    assert respuesta["sesion"]["ajuste"] == {
        "segundosPorKm": 30,
        "ritmoOriginal": "3:50",
        "ritmoAjustado": "4:20",
    }
    assert respuesta["veredicto"]["nivel"] == "ajuste"


def test_miercoles_sin_calor_no_trae_ajuste():
    respuesta = hoy(MIERCOLES, sensacion=14)

    assert "ajuste" not in respuesta["sesion"]
    assert respuesta["veredicto"]["nivel"] == "go"


def test_domingo_suave_con_calor_no_ajusta_ritmo_ni_veredicto():
    respuesta = hoy(DOMINGO, sensacion=30)

    assert respuesta["sesion"]["titulo"] == "Rodaje suave 7 km"
    assert "ajuste" not in respuesta["sesion"]
    assert respuesta["veredicto"]["nivel"] == "go"


def test_lunes_sin_running_trae_gimnasio_y_veredicto_sin_running():
    respuesta = hoy(LUNES)

    assert respuesta["sesion"] is None
    assert respuesta["gimnasio"]["rutina"] == "Pierna"
    assert respuesta["veredicto"]["nivel"] == "sin_running"


def test_miercoles_no_tiene_gimnasio():
    assert hoy(MIERCOLES)["gimnasio"] is None


def test_estado_sale_de_las_metricas():
    assert hoy(MIERCOLES)["estado"] == {
        "sueno": {"puntaje": 81, "segundos": 26700},
        "hrv": 58,
        "hrvRango": [50, 70],
        "bateria": 82,
        "readiness": None,
        "pasos": 3420,
    }


def test_sin_metricas_da_veredicto_sin_datos_y_estado_nulo():
    respuesta = armar_hoy(
        ahora=MIERCOLES, metricas=None, km_por_dia={}, horas_clima=clima(MIERCOLES, 14)
    )

    assert respuesta["veredicto"]["nivel"] == "sin_datos"
    assert respuesta["estado"] == {
        "sueno": None,
        "hrv": None,
        "hrvRango": None,
        "bateria": None,
        "readiness": None,
        "pasos": None,
    }


def test_sin_clima_devuelve_clima_nulo_y_sin_ajuste():
    respuesta = hoy(MIERCOLES, sensacion=None)

    assert respuesta["clima"] is None
    assert "ajuste" not in respuesta["sesion"]


def test_la_fecha_es_la_de_hoy():
    assert hoy(MIERCOLES)["fecha"] == "2026-12-09"


def test_semana_tiene_siete_dias_de_lunes_a_domingo():
    semana = hoy(MIERCOLES)["semana"]

    assert [(d["dia"], d["tipo"]) for d in semana] == [
        ("lun", "gimnasio"),
        ("mar", "gimnasio"),
        ("mié", "running"),
        ("jue", "doble"),
        ("vie", "gimnasio"),
        ("sáb", "running"),
        ("dom", "doble"),
    ]


def test_semana_marca_cumplida_parcial_pendiente_y_deja_el_futuro_sin_estado():
    km = {date(2026, 12, 9): 9.0, date(2026, 12, 10): 4.0}

    semana = hoy(SABADO, km=km)["semana"]

    estados = {d["dia"]: d["estado"] for d in semana}
    assert estados == {
        "lun": None,
        "mar": None,
        "mié": "cumplida",
        "jue": "parcial",
        "vie": None,
        "sáb": "pendiente",
        "dom": None,
    }


def test_semana_marca_salteada_un_dia_pasado_sin_actividad():
    semana = hoy(SABADO, km={})["semana"]

    assert {d["dia"]: d["estado"] for d in semana}["mié"] == "salteada"
