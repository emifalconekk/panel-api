from datetime import date

from app.hoy.plan_semanal import gimnasio_del_dia, running_del_dia

LUNES = date(2026, 12, 7)
MIERCOLES = date(2026, 12, 9)
SABADO = date(2026, 12, 12)
DOMINGO = date(2026, 12, 13)


def test_miercoles_es_de_calidad():
    sesion = running_del_dia(MIERCOLES)

    assert sesion["titulo"] == "Series 6×800 m"
    assert sesion["calidad"] is True
    assert sesion["km"] == 9
    assert sesion["ritmo_rapido_seg"] == 230
    assert sesion["pasos"][0] == "Calentamiento 2 km @ 5:30/km"


def test_sabado_es_running_de_10_km():
    sesion = running_del_dia(SABADO)

    assert sesion["titulo"] == "Running 10 km"
    assert sesion["km"] == 10
    assert sesion["calidad"] is False
    assert sesion["ritmo_rapido_seg"] is None


def test_lunes_no_corre():
    assert running_del_dia(LUNES) is None


def test_lunes_es_pierna():
    gimnasio = gimnasio_del_dia(LUNES)

    assert gimnasio["rutina"] == "Pierna"
    assert gimnasio["ejercicios"] == ["Sentadilla", "Peso muerto rumano", "Zancadas", "Gemelos"]


def test_miercoles_no_tiene_gimnasio():
    assert gimnasio_del_dia(MIERCOLES) is None


def test_domingo_hay_running_y_gimnasio():
    assert running_del_dia(DOMINGO)["titulo"] == "Rodaje suave 7 km"
    assert gimnasio_del_dia(DOMINGO)["rutina"] == "Push"
