import json
from pathlib import Path

import httpx
import pytest

from app.clima.cliente import ClimaOpenMeteo, ErrorClima

FIXTURE = Path(__file__).parent / "fixtures" / "clima" / "pronostico.json"


def cliente_con(manejador):
    return ClimaOpenMeteo(transporte=httpx.MockTransport(manejador))


def respuesta_valida(_peticion):
    return httpx.Response(200, json=json.loads(FIXTURE.read_text(encoding="utf-8")))


def test_pide_el_pronostico_de_las_coordenadas_con_zona_horaria_automatica():
    recibida = {}

    def manejador(peticion):
        recibida["parametros"] = dict(peticion.url.params)
        return respuesta_valida(peticion)

    horas = cliente_con(manejador).pronostico_por_hora(-34.9, -56.16)

    assert recibida["parametros"]["latitude"] == "-34.9"
    assert recibida["parametros"]["longitude"] == "-56.16"
    assert recibida["parametros"]["timezone"] == "auto"
    assert "apparent_temperature" in recibida["parametros"]["hourly"]
    assert len(horas) == 3
    assert horas[0].temperatura == 20.1


@pytest.mark.parametrize("estado", [429, 500])
def test_un_estado_http_de_error_levanta_error_clima(estado):
    with pytest.raises(ErrorClima, match=str(estado)):
        cliente_con(lambda _: httpx.Response(estado)).pronostico_por_hora(-34.9, -56.16)


def test_una_respuesta_que_no_es_json_levanta_error_clima():
    cliente = cliente_con(lambda _: httpx.Response(200, text="<html>"))

    with pytest.raises(ErrorClima):
        cliente.pronostico_por_hora(-34.9, -56.16)


def test_un_fallo_de_red_levanta_error_clima():
    def manejador(peticion):
        raise httpx.ConnectTimeout("sin conexión", request=peticion)

    with pytest.raises(ErrorClima):
        cliente_con(manejador).pronostico_por_hora(-34.9, -56.16)
