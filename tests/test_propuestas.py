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
    "que_cambia": "Calidad del miércoles",
    "propuesta": "6 x 800 m en vez de 5 x 800 m",
    "motivo": "HRV estable y Body Battery alto toda la semana",
}
HILO = {"configurable": {"thread_id": "chat-de-prueba"}}
CONTEXTO = ContextoAgente(conexion=None, clima=None, ahora=datetime(2026, 12, 6))


def armar_grafo():
    pedido = {"name": "proponer_cambio", "args": CAMBIO, "id": "llamada-1"}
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
    assert set(campos) == set(CAMBIO)


def test_proponer_pausa_el_grafo_con_la_propuesta():
    salida = proponer(armar_grafo())

    assert salida["__interrupt__"][0].value == CAMBIO
    assert not [m for m in salida["messages"] if isinstance(m, ToolMessage)]


def test_al_aprobar_el_modelo_se_entera():
    grafo = armar_grafo()
    proponer(grafo)

    [resultado] = decidir(grafo, aprobado=True)

    assert "aprobó" in resultado


def test_al_rechazar_el_modelo_se_entera():
    grafo = armar_grafo()
    proponer(grafo)

    [resultado] = decidir(grafo, aprobado=False)

    assert "rechazó" in resultado
