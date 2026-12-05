from datetime import datetime

from app.clima.traduccion import HoraClima
from app.hoy.clima_del_dia import clima_del_dia, sensacion_peor_hora

HOY = "2026-12-05"


def hora(texto, sensacion, dia=HOY):
    return HoraClima(
        hora=f"{dia}T{texto}",
        temperatura=20.0,
        sensacion=sensacion,
        humedad=50,
        prob_lluvia=10,
        viento=12.0,
        uv=3.0,
    )


def pronostico():
    return [
        hora("08:00", 35),
        hora("10:00", 22),
        hora("15:00", 31),
        hora("19:00", 26),
        hora("22:00", 40),
        hora("09:00", 18, dia="2026-12-06"),
    ]


def test_peor_hora_es_la_de_mayor_sensacion_desde_ahora():
    clima = clima_del_dia(pronostico(), datetime(2026, 12, 5, 10, 30))

    assert clima["peorHora"]["hora"] == f"{HOY}T15:00"
    assert clima["peorHora"]["sensacion"] == 31


def test_incluye_la_hora_actual_en_el_calculo():
    clima = clima_del_dia(pronostico(), datetime(2026, 12, 5, 8, 15))

    assert clima["peorHora"]["hora"] == f"{HOY}T08:00"


def test_horas_solo_incluyen_el_dia_de_hoy_en_camel_case():
    clima = clima_del_dia(pronostico(), datetime(2026, 12, 5, 10, 0))

    assert len(clima["horas"]) == 5
    assert clima["horas"][0] == {
        "hora": f"{HOY}T08:00",
        "temperatura": 20.0,
        "sensacion": 35,
        "humedad": 50,
        "probLluvia": 10,
        "viento": 12.0,
        "uv": 3.0,
    }


def test_pasadas_las_21_no_hay_peor_hora():
    clima = clima_del_dia(pronostico(), datetime(2026, 12, 5, 21, 30))

    assert clima["peorHora"] is None
    assert len(clima["horas"]) == 5


def test_sin_pronostico_devuelve_none():
    assert clima_del_dia(None, datetime(2026, 12, 5, 10, 0)) is None
    assert clima_del_dia([], datetime(2026, 12, 5, 10, 0)) is None


def test_ignora_horas_sin_sensacion():
    horas = [hora("12:00", None), hora("13:00", 24)]

    clima = clima_del_dia(horas, datetime(2026, 12, 5, 10, 0))

    assert clima["peorHora"]["hora"] == f"{HOY}T13:00"


def test_si_ninguna_hora_tiene_sensacion_no_hay_peor_hora():
    clima = clima_del_dia([hora("12:00", None)], datetime(2026, 12, 5, 10, 0))

    assert clima["peorHora"] is None


def test_sensacion_de_la_peor_hora():
    clima = clima_del_dia(pronostico(), datetime(2026, 12, 5, 10, 0))

    assert sensacion_peor_hora(clima) == 31


def test_sensacion_sin_clima_o_sin_peor_hora_es_none():
    assert sensacion_peor_hora(None) is None
    assert sensacion_peor_hora({"peorHora": None, "horas": []}) is None
