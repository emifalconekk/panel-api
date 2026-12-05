import pytest

from app.reglas.estado_de_sesion import estado_de_sesion


@pytest.mark.parametrize(
    ("km_hechos", "esperado"),
    [
        (10.0, "cumplida"),
        (12.0, "cumplida"),
        (9.0, "cumplida"),
        (8.9, "parcial"),
        (5.0, "parcial"),
        (4.9, "salteada"),
        (0.0, "salteada"),
    ],
)
def test_compara_lo_hecho_con_lo_planeado_en_un_dia_pasado(km_hechos, esperado):
    assert estado_de_sesion(km_planeados=10.0, km_hechos=km_hechos, es_hoy=False) == esperado


def test_un_dia_pasado_sin_actividad_es_salteada():
    assert estado_de_sesion(km_planeados=10.0, km_hechos=None, es_hoy=False) == "salteada"


def test_hoy_sin_actividad_todavia_esta_pendiente():
    assert estado_de_sesion(km_planeados=10.0, km_hechos=None, es_hoy=True) == "pendiente"


def test_hoy_con_actividad_se_compara_igual_que_un_dia_pasado():
    assert estado_de_sesion(km_planeados=10.0, km_hechos=9.5, es_hoy=True) == "cumplida"


def test_sin_km_planeados_no_divide_por_cero():
    assert estado_de_sesion(km_planeados=0, km_hechos=3.0, es_hoy=False) == "cumplida"
