import json

import httpx
import pytest

from app.garmin.cliente import ClienteGarmin, ErrorGarmin

URL = "https://worker.example/mcp"


def respuesta_de_herramienta(datos, *, es_error=False):
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {"content": [{"type": "text", "text": json.dumps(datos)}], "isError": es_error},
    }


def cliente_con(manejador):
    return ClienteGarmin(URL, "gpk_de_prueba", transporte=httpx.MockTransport(manejador))


def test_llama_a_la_herramienta_con_la_clave_y_devuelve_los_datos():
    recibido = {}

    def manejador(peticion):
        recibido["cabeceras"] = peticion.headers
        recibido["cuerpo"] = json.loads(peticion.content)
        return httpx.Response(200, json=respuesta_de_herramienta({"pasos": 5585}))

    datos = cliente_con(manejador).llamar("get_daily_summary", {"date": "2026-12-04"})

    assert datos == {"pasos": 5585}
    assert recibido["cabeceras"]["authorization"] == "Bearer gpk_de_prueba"
    assert recibido["cabeceras"]["accept"] == "application/json, text/event-stream"
    assert recibido["cuerpo"]["method"] == "tools/call"
    assert recibido["cuerpo"]["params"] == {
        "name": "get_daily_summary",
        "arguments": {"date": "2026-12-04"},
    }


def test_una_lista_vacia_es_un_dato_valido():
    cliente = cliente_con(lambda _: httpx.Response(200, json=respuesta_de_herramienta([])))

    assert cliente.llamar("get_training_readiness", {"date": "2026-12-04"}) == []


@pytest.mark.parametrize("estado", [401, 429, 500])
def test_un_estado_http_de_error_levanta_error_garmin(estado):
    cliente = cliente_con(lambda _: httpx.Response(estado))

    with pytest.raises(ErrorGarmin, match=str(estado)):
        cliente.llamar("get_hrv_data", {})


def test_un_error_de_la_herramienta_levanta_error_garmin_con_su_texto():
    cliente = cliente_con(
        lambda _: httpx.Response(200, json=respuesta_de_herramienta("Garmin caído", es_error=True))
    )

    with pytest.raises(ErrorGarmin, match="Garmin caído"):
        cliente.llamar("get_hrv_data", {})


def test_un_error_jsonrpc_levanta_error_garmin():
    cuerpo = {"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Tool not found"}}
    cliente = cliente_con(lambda _: httpx.Response(200, json=cuerpo))

    with pytest.raises(ErrorGarmin, match="Tool not found"):
        cliente.llamar("no_existe", {})


def test_un_error_de_la_herramienta_en_texto_plano_tambien_es_error_garmin():
    cuerpo = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "content": [{"type": "text", "text": "Sesión de Garmin vencida"}],
            "isError": True,
        },
    }
    cliente = cliente_con(lambda _: httpx.Response(200, json=cuerpo))

    with pytest.raises(ErrorGarmin, match="Sesión de Garmin vencida"):
        cliente.llamar("get_hrv_data", {})
