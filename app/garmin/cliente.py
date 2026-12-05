import json

import httpx


class ErrorGarmin(Exception):
    pass


class ClienteGarmin:
    def __init__(self, url, clave, transporte=None):
        self._url = url
        self._cabeceras = {
            "Authorization": f"Bearer {clave}",
            # Sin este Accept el Worker responde 406.
            "Accept": "application/json, text/event-stream",
        }
        self._http = httpx.Client(transport=transporte, timeout=60)

    def llamar(self, herramienta, argumentos):
        cuerpo = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": herramienta, "arguments": argumentos},
        }
        respuesta = self._http.post(self._url, headers=self._cabeceras, json=cuerpo)
        if respuesta.status_code != 200:
            raise ErrorGarmin(f"El Worker respondió {respuesta.status_code}")
        return _datos_de(respuesta.json())


def _datos_de(mensaje):
    if "error" in mensaje:
        raise ErrorGarmin(mensaje["error"]["message"])
    resultado = mensaje["result"]
    texto = resultado["content"][0]["text"]
    if resultado.get("isError"):
        raise ErrorGarmin(_texto_del_error(texto))
    return json.loads(texto)


def _texto_del_error(texto):
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        return texto
