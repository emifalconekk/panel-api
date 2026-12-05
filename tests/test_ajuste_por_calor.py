import pytest

from app.reglas.ajuste_por_calor import segundos_extra_por_calor


@pytest.mark.parametrize(
    ("sensacion", "esperado"),
    [
        (5.0, 0),
        (15.0, 0),
        (16.0, 2),
        (17.5, 5),
        (22.0, 14),
        (30.0, 30),
        (40.0, 30),
    ],
)
def test_suma_dos_segundos_por_km_por_cada_grado_sobre_15_con_tope_de_30(sensacion, esperado):
    assert segundos_extra_por_calor(sensacion) == esperado


def test_sin_dato_de_sensacion_no_ajusta():
    assert segundos_extra_por_calor(None) == 0
