import pytest

from app.reglas.veredicto import veredicto


def metricas(**cambios):
    normales = {
        "sueno_puntaje": 81,
        "hrv_noche": 58,
        "hrv_rango_bajo": 52,
        "bateria_al_despertar": 82,
        "readiness": 72,
    }
    return {**normales, **cambios}


def decidir(datos, *, corre_hoy=True, segundos_calor=0):
    return veredicto(datos, corre_hoy=corre_hoy, segundos_calor=segundos_calor)


def test_sin_metricas_de_hoy_es_sin_datos():
    assert decidir(None)["nivel"] == "sin_datos"


def test_sin_datos_gana_aunque_no_corra():
    assert decidir(None, corre_hoy=False)["nivel"] == "sin_datos"


def test_si_hoy_no_corre_es_sin_running():
    assert decidir(metricas(), corre_hoy=False)["nivel"] == "sin_running"


def test_con_todo_en_rango_y_sin_calor_dice_dale_como_esta_planeado():
    resultado = decidir(metricas())

    assert resultado == {
        "nivel": "go",
        "titulo": "Dale como está planeado",
        "razon": "Todo dentro de tu rango normal.",
    }


@pytest.mark.parametrize(
    ("cambio", "motivo"),
    [
        ({"hrv_noche": 51}, "HRV"),
        ({"sueno_puntaje": 59}, "sueño"),
        ({"bateria_al_despertar": 34}, "batería"),
        ({"readiness": 39}, "readiness"),
    ],
)
def test_una_metrica_bajo_su_umbral_pide_ajuste_y_lo_explica(cambio, motivo):
    resultado = decidir(metricas(**cambio))

    assert resultado["nivel"] == "ajuste"
    assert resultado["titulo"] == "Dale, con un ajuste"
    assert motivo in resultado["razon"]


@pytest.mark.parametrize(
    "cambio",
    [{"hrv_noche": 52}, {"sueno_puntaje": 60}, {"bateria_al_despertar": 35}, {"readiness": 40}],
)
def test_justo_en_el_umbral_todavia_esta_bien(cambio):
    assert decidir(metricas(**cambio))["nivel"] == "go"


@pytest.mark.parametrize(
    "cambio",
    [
        {"hrv_noche": None},
        {"hrv_rango_bajo": None},
        {"sueno_puntaje": None},
        {"bateria_al_despertar": None},
        {"readiness": None},
    ],
)
def test_una_metrica_sin_dato_no_cuenta_en_contra(cambio):
    assert decidir(metricas(**cambio))["nivel"] == "go"


def test_el_calor_pide_ajuste_y_lo_explica():
    resultado = decidir(metricas(), segundos_calor=4)

    assert resultado["nivel"] == "ajuste"
    assert "calor" in resultado["razon"]


def test_con_varios_motivos_los_nombra_a_todos():
    resultado = decidir(metricas(sueno_puntaje=50, readiness=30), segundos_calor=4)

    assert all(motivo in resultado["razon"] for motivo in ("sueño", "readiness", "calor"))
