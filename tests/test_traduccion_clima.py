import json
from pathlib import Path

from app.clima.traduccion import HoraClima, horas_de_pronostico

FIXTURE = Path(__file__).parent / "fixtures" / "clima" / "pronostico.json"


def pronostico():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_convierte_las_columnas_de_la_respuesta_en_una_hora_por_fila():
    horas = horas_de_pronostico(pronostico())

    assert len(horas) == 3
    assert horas[0] == HoraClima(
        hora="2026-12-05T00:00",
        temperatura=20.1,
        sensacion=17.8,
        humedad=51,
        prob_lluvia=0,
        viento=15.1,
        uv=0.0,
    )


def test_un_valor_nulo_de_la_api_queda_como_none():
    horas = horas_de_pronostico(pronostico())

    assert horas[2].uv is None
