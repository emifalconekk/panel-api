"""De una propuesta aprobada a un entrenamiento de Garmin, sin red."""

import json

import httpx
import pytest

from app.garmin.cliente import ClienteGarmin, ErrorGarmin
from app.reloj.mandar import mandar_al_reloj
from app.reloj.sesion import describir, entrenamiento_de_garmin, error_de_sesion

SERIES = {
    "fecha": "2026-12-09",
    "tipo": "series",
    "repeticiones": 7,
    "metros": 800,
    "ritmo": "3:50",
    "motivo": "HRV estable",
}
CONTINUO = {
    "fecha": "2026-12-12",
    "tipo": "continuo",
    "km": 11,
    "ritmo": "5:05",
    "motivo": "Tres semanas completas",
}
RITMO_DE_SERIES = {"type": "pace", "min": "3:45", "max": "3:55"}


def test_una_sesion_completa_no_tiene_error():
    assert error_de_sesion(SERIES) is None
    assert error_de_sesion(CONTINUO) is None


@pytest.mark.parametrize(
    ("cambio", "se_queja_de"),
    [
        ({"tipo": "fondo"}, "tipo"),
        ({"metros": None}, "metros"),
        ({"repeticiones": 0}, "repeticiones"),
        ({"ritmo": "rápido"}, "m:ss"),
    ],
)
def test_una_sesion_de_series_incompleta_explica_que_falta(cambio, se_queja_de):
    assert se_queja_de in error_de_sesion({**SERIES, **cambio})


def test_un_continuo_sin_km_explica_que_falta():
    assert "km" in error_de_sesion({**CONTINUO, "km": None})


def test_la_descripcion_sale_de_los_campos():
    assert describir(SERIES) == "7 × 800 m @ 3:50/km, con 2' de trote entre pasadas"
    assert describir({**CONTINUO, "km": 10.5}) == "10.5 km @ 5:05/km"


def test_las_series_llevan_entrada_en_calor_pasadas_y_enfriamiento():
    entrenamiento = entrenamiento_de_garmin(SERIES)

    assert entrenamiento["name"] == "Panel · 7 × 800 m"
    assert entrenamiento["sport"] == "running"
    assert entrenamiento["description"] == "HRV estable"
    assert entrenamiento["steps"] == [
        {"type": "warmup", "meters": 2000},
        {
            "type": "repeat",
            "iterations": 7,
            "steps": [
                {"type": "interval", "meters": 800, "target": RITMO_DE_SERIES},
                {"type": "recovery", "seconds": 120},
            ],
        },
        {"type": "cooldown", "meters": 1500},
    ]


def test_un_continuo_es_un_solo_tramo_al_ritmo():
    entrenamiento = entrenamiento_de_garmin(CONTINUO)

    assert entrenamiento["name"] == "Panel · 11 km"
    assert entrenamiento["steps"] == [
        {
            "type": "interval",
            "meters": 11000,
            "target": {"type": "pace", "min": "5:00", "max": "5:10"},
        }
    ]


def worker_falso(respuestas):
    """Un Worker de Garmin en memoria: anota cada herramienta pedida y responde en orden."""
    pedidos = []

    def responder(pedido):
        cuerpo = json.loads(pedido.content)
        pedidos.append(cuerpo["params"])
        texto, es_error = respuestas[len(pedidos) - 1]
        resultado = {"content": [{"type": "text", "text": texto}], "isError": es_error}
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": resultado})

    cliente = ClienteGarmin("http://worker", "gpk_falsa", httpx.MockTransport(responder))
    return cliente, pedidos


def test_mandar_al_reloj_crea_el_entrenamiento_y_lo_agenda_en_la_fecha():
    cliente, pedidos = worker_falso(
        [(json.dumps({"workoutId": 42, "name": "Panel · 7 × 800 m"}), False), ("{}", False)]
    )

    mandar_al_reloj(cliente, SERIES)

    assert [p["name"] for p in pedidos] == ["create_workout", "schedule_workout"]
    assert pedidos[0]["arguments"] == entrenamiento_de_garmin(SERIES)
    assert pedidos[1]["arguments"] == {"workoutId": 42, "date": "2026-12-09"}


def test_si_no_se_puede_agendar_avisa_que_quedo_creado_sin_fecha():
    cliente, _ = worker_falso([(json.dumps({"workoutId": 42}), False), ("Garmin caído", True)])

    with pytest.raises(ErrorGarmin, match="Panel · 7 × 800 m"):
        mandar_al_reloj(cliente, SERIES)
