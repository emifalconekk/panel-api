"""Criterios de la 2.1 (como GAI-18 del Reto), con un modelo falso: no se llama a Gemini."""

from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from app.ia.contexto import ContextoAgente
from app.ia.grafo import TEXTO_SIN_RESPUESTA, construir_grafo
from tests.falsos import ModeloFalso


@tool
def hora_de_salida() -> str:
    """Herramienta de mentira para los tests."""
    return "07:00"


def pide_herramienta(numero):
    pedido = {"name": "hora_de_salida", "args": {}, "id": f"llamada-{numero}"}
    return AIMessage(content="", tool_calls=[pedido])


def preguntar(modelo, limite=3):
    grafo = construir_grafo(modelo, [hora_de_salida], limite_de_herramientas=limite)
    contexto = ContextoAgente(conexion="conexion-secreta", clima=None, ahora=datetime(2026, 12, 6))
    return grafo.invoke({"messages": [HumanMessage("¿A qué hora salgo?")]}, context=contexto)


def test_pasa_por_la_herramienta_y_termina_con_la_respuesta():
    modelo = ModeloFalso(messages=iter([pide_herramienta(1), AIMessage("Salís a las 7.")]))

    estado = preguntar(modelo)

    resultados = [m for m in estado["messages"] if isinstance(m, ToolMessage)]
    assert [r.content for r in resultados] == ["07:00"]
    assert estado["messages"][-1].content == "Salís a las 7."
    assert estado["llamadas_a_herramientas"] == 1


def test_corta_en_el_limite_y_responde_que_no_sabe():
    modelo = ModeloFalso(messages=iter([pide_herramienta(n) for n in range(10)]))

    estado = preguntar(modelo, limite=3)

    assert estado["llamadas_a_herramientas"] == 3
    assert estado["messages"][-1].content == TEXTO_SIN_RESPUESTA


def test_el_modelo_sabe_que_dia_es_hoy():
    # Sin la fecha, Gemini adivinó que "el viernes pasado" era el 16/05/2025.
    modelo = ModeloFalso(messages=iter([AIMessage("Listo.")]))

    preguntar(modelo)

    instrucciones = modelo.recibidos[0][0].content
    assert "2026-12-06" in instrucciones


def test_el_modelo_sabe_que_dia_de_la_semana_es():
    # Con solo la fecha, Gemini ubicó "el miércoles" en un martes.
    modelo = ModeloFalso(messages=iter([AIMessage("Listo.")]))

    preguntar(modelo)

    assert "domingo" in modelo.recibidos[0][0].content


def test_la_conexion_no_viaja_en_el_estado():
    modelo = ModeloFalso(messages=iter([pide_herramienta(1), AIMessage("Listo.")]))

    estado = preguntar(modelo)

    assert "conexion-secreta" not in repr(estado)
