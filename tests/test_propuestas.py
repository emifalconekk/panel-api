"""Criterios del paso 4 (como GAI-21 del Reto): proponer un cambio pausa hasta tu decisión."""

from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.ia.contexto import ContextoAgente
from app.ia.grafo import construir_grafo
from app.ia.herramientas import proponer_cambio
from tests.falsos import ModeloFalso

CAMBIO = {
    "fecha": "2026-12-09",
    "tipo": "series",
    "repeticiones": 6,
    "metros": 800,
    "ritmo": "3:50",
    "motivo": "HRV estable y Body Battery alto toda la semana",
}
HILO = {"configurable": {"thread_id": "chat-de-prueba"}}
CONTEXTO = ContextoAgente(conexion=None, clima=None, ahora=datetime(2026, 12, 6))


def armar_grafo(cambio=CAMBIO):
    pedido = {"name": "proponer_cambio", "args": cambio, "id": "llamada-1"}
    modelo = ModeloFalso(
        messages=iter([AIMessage(content="", tool_calls=[pedido]), AIMessage("Entendido.")])
    )
    return construir_grafo(modelo, [proponer_cambio], checkpointer=InMemorySaver())


def proponer(grafo):
    pregunta = {"messages": [HumanMessage("¿Puedo apretar el miércoles?")]}
    return grafo.invoke(pregunta, HILO, context=CONTEXTO)


def decidir(grafo, aprobado):
    estado = grafo.invoke(Command(resume=aprobado), HILO, context=CONTEXTO)
    return [m.content for m in estado["messages"] if isinstance(m, ToolMessage)]


def test_el_modelo_completa_una_propuesta_estructurada():
    campos = proponer_cambio.tool_call_schema.model_json_schema()["properties"]
    # 2.8: campos en vez de texto libre, para poder armar el workout de Garmin.
    assert set(campos) == {"fecha", "tipo", "km", "repeticiones", "metros", "ritmo", "motivo"}


def test_proponer_pausa_el_grafo_con_la_propuesta():
    salida = proponer(armar_grafo())

    assert salida["__interrupt__"][0].value == CAMBIO
    assert not [m for m in salida["messages"] if isinstance(m, ToolMessage)]


def test_al_aprobar_el_modelo_se_entera():
    grafo = armar_grafo()
    proponer(grafo)

    [resultado] = decidir(grafo, aprobado=True)

    assert "aprobó" in resultado
    # 2.8: aprobar solo retoma el grafo después de mandar la sesión al reloj.
    assert "reloj" in resultado


def test_al_rechazar_el_modelo_se_entera():
    grafo = armar_grafo()
    proponer(grafo)

    [resultado] = decidir(grafo, aprobado=False)

    assert "rechazó" in resultado


def resultados_sin_pausa(salida):
    assert "__interrupt__" not in salida
    return [m.content for m in salida["messages"] if isinstance(m, ToolMessage)]


def test_una_sesion_pasada_es_de_solo_consulta():
    # CONTEXTO dice que hoy es 2026-12-06: el 05 ya pasó.
    salida = proponer(armar_grafo({**CAMBIO, "fecha": "2026-12-05"}))

    [resultado] = resultados_sin_pausa(salida)
    assert "solo consulta" in resultado


def test_la_sesion_de_hoy_todavia_se_puede_proponer():
    salida = proponer(armar_grafo({**CAMBIO, "fecha": "2026-12-06"}))

    assert salida["__interrupt__"][0].value["fecha"] == "2026-12-06"


def test_una_fecha_invalida_le_explica_el_formato_al_modelo():
    salida = proponer(armar_grafo({**CAMBIO, "fecha": "el miércoles"}))

    [resultado] = resultados_sin_pausa(salida)
    assert "AAAA-MM-DD" in resultado


def test_una_sesion_incompleta_le_explica_al_modelo_que_falta():
    salida = proponer(armar_grafo({**CAMBIO, "metros": None}))

    [resultado] = resultados_sin_pausa(salida)
    assert "metros" in resultado
