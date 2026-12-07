"""Criterios de la 2.1 (como GAI-18 del Reto), con un modelo falso: no se llama a Gemini."""

import json
from datetime import date, datetime

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from app.ia.contexto import ContextoAgente
from app.ia.grafo import TEXTO_SIN_RESPUESTA, construir_grafo
from tests.falsos import ModeloFalso


@tool
def buscar_en_notas(consulta: str) -> str:
    """Herramienta de mentira: siempre trae dos fragmentos."""
    return json.dumps([{"n": 1, "texto": "Bajá el ritmo."}, {"n": 2, "texto": "Agua con sal."}])


def pide_notas():
    pedido = {"name": "buscar_en_notas", "args": {"consulta": "calor"}, "id": "notas-1"}
    return AIMessage(content="", tool_calls=[pedido])


@tool
def hora_de_salida() -> str:
    """Herramienta de mentira para los tests."""
    return "07:00"


def pide_herramienta(numero):
    pedido = {"name": "hora_de_salida", "args": {}, "id": f"llamada-{numero}"}
    return AIMessage(content="", tool_calls=[pedido])


def preguntar(modelo, limite=3):
    herramientas = [hora_de_salida, buscar_en_notas]
    grafo = construir_grafo(modelo, herramientas, limite_de_herramientas=limite)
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


# Criterios del nodo verificar_citas (como GAI-20 del Reto).


def test_borra_la_cita_inventada_y_deja_la_valida():
    respuesta = AIMessage("Con calor bajá el ritmo [1] y dormí 9 horas [5].")
    modelo = ModeloFalso(messages=iter([pide_notas(), respuesta]))

    estado = preguntar(modelo)

    assert estado["messages"][-1].content == "Con calor bajá el ritmo [1] y dormí 9 horas."
    # Reemplaza la respuesta, no agrega otra: la cita inventada no queda en ningún lado.
    assert "[5]" not in repr(estado["messages"])


def test_si_todas_las_citas_eran_inventadas_responde_que_no_sabe():
    modelo = ModeloFalso(messages=iter([AIMessage("Dormí 9 horas [3].")]))

    estado = preguntar(modelo)

    assert estado["messages"][-1].content == TEXTO_SIN_RESPUESTA


def test_verifica_tambien_respuestas_en_bloques_como_las_de_gemini():
    # Gemini 3.5 devuelve el contenido como lista de bloques, no como texto.
    bloques = [{"type": "text", "text": "Dormí 9 horas [3]."}]
    modelo = ModeloFalso(messages=iter([AIMessage(content=bloques)]))

    estado = preguntar(modelo)

    assert estado["messages"][-1].content == TEXTO_SIN_RESPUESTA


def test_en_el_chat_de_una_sesion_el_modelo_sabe_cual_es():
    modelo = ModeloFalso(messages=iter([AIMessage("Listo.")]))
    grafo = construir_grafo(modelo, [hora_de_salida])
    contexto = ContextoAgente(
        conexion=None, clima=None, ahora=datetime(2026, 12, 6), sesion=date(2026, 12, 9)
    )

    grafo.invoke({"messages": [HumanMessage("¿Puedo apretar?")]}, context=contexto)

    assert "sesión del miércoles 2026-12-09" in modelo.recibidos[0][0].content
