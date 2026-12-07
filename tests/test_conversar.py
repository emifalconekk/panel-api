from datetime import datetime

import pytest
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

from app.chat.conversar import (
    PropuestaInexistente,
    aprobar,
    conversar,
    leer_conversacion,
)
from app.garmin.cliente import ErrorGarmin
from app.ia.contexto import ContextoAgente
from app.ia.grafo import construir_grafo
from app.ia.herramientas import proponer_cambio
from tests.falsos import ModeloFalso, RelojFalso

CAMBIO = {
    "fecha": "2026-12-09",
    "tipo": "series",
    "repeticiones": 6,
    "metros": 800,
    "ritmo": "3:50",
    "motivo": "HRV estable toda la semana",
}


def pide_propuesta():
    pedido = {"name": "proponer_cambio", "args": CAMBIO, "id": "llamada-1"}
    return AIMessage(content="", tool_calls=[pedido])


def agente_que_responde(*respuestas):
    modelo = ModeloFalso(messages=iter(respuestas))
    return construir_grafo(modelo, [proponer_cambio], checkpointer=InMemorySaver())


@pytest.fixture
def contexto(conexion):
    return ContextoAgente(conexion=conexion, clima=None, ahora=datetime(2026, 12, 7, 10, 0))


def estado_de_la_propuesta(conexion, propuesta_id):
    return conexion.execute(
        "SELECT estado FROM propuestas WHERE id = %s", (propuesta_id,)
    ).fetchone()[0]


def test_sin_propuesta_devuelve_la_respuesta_del_modelo(conexion, contexto):
    agente = agente_que_responde(AIMessage("Hoy toca pierna."))

    resultado = conversar(agente, conexion, "general", "¿Qué toca hoy?", contexto)

    assert resultado == {"respuesta": "Hoy toca pierna."}


def test_una_propuesta_queda_guardada_y_pendiente(conexion, contexto):
    agente = agente_que_responde(pide_propuesta())

    resultado = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)

    propuesta = resultado["propuesta"]
    # 2.8: el texto sale de los campos, no lo escribe la IA.
    assert "6 × 800 m @ 3:50/km" in propuesta["texto"]
    assert estado_de_la_propuesta(conexion, propuesta["id"]) == "pendiente"


def test_aprobar_retoma_el_grafo_y_marca_la_propuesta(conexion, contexto):
    agente = agente_que_responde(pide_propuesta(), AIMessage("Listo, queda en 6 x 800."))
    propuesta = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)["propuesta"]

    aprobar(agente, conexion, propuesta["id"], contexto, RelojFalso())

    assert estado_de_la_propuesta(conexion, propuesta["id"]) == "aprobada"
    mensajes = leer_conversacion(agente, conexion, "2026-12-09")
    assert mensajes[-1] == {"autor": "ia", "texto": "Listo, queda en 6 x 800."}


def test_no_se_aprueba_dos_veces_ni_una_que_no_existe(conexion, contexto):
    agente = agente_que_responde(pide_propuesta(), AIMessage("Listo."))
    propuesta = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)["propuesta"]
    aprobar(agente, conexion, propuesta["id"], contexto, RelojFalso())

    with pytest.raises(PropuestaInexistente):
        aprobar(agente, conexion, propuesta["id"], contexto, RelojFalso())
    with pytest.raises(PropuestaInexistente):
        aprobar(agente, conexion, "no-existe", contexto, RelojFalso())


def test_escribir_otra_cosa_rechaza_la_propuesta_pendiente(conexion, contexto):
    agente = agente_que_responde(
        pide_propuesta(), AIMessage("Ok, la dejamos como está."), AIMessage("Dormiste 7 h.")
    )
    propuesta = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)["propuesta"]

    resultado = conversar(agente, conexion, "2026-12-09", "¿Cómo dormí?", contexto)

    assert resultado == {"respuesta": "Dormiste 7 h."}
    assert estado_de_la_propuesta(conexion, propuesta["id"]) == "rechazada"


def test_la_conversacion_muestra_solo_lo_que_se_dijeron(conexion, contexto):
    agente = agente_que_responde(AIMessage("Hoy toca pierna."))
    conversar(agente, conexion, "general", "¿Qué toca hoy?", contexto)

    assert leer_conversacion(agente, conexion, "general") == [
        {"autor": "yo", "texto": "¿Qué toca hoy?"},
        {"autor": "ia", "texto": "Hoy toca pierna."},
    ]


def test_la_propuesta_pendiente_aparece_al_final_con_su_boton(conexion, contexto):
    agente = agente_que_responde(pide_propuesta())
    propuesta = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)["propuesta"]

    mensajes = leer_conversacion(agente, conexion, "2026-12-09")

    assert mensajes[0] == {"autor": "yo", "texto": "¿Puedo apretar?"}
    assert mensajes[-1]["propuesta"] == propuesta


def test_un_chat_sin_mensajes_esta_vacio(conexion):
    agente = agente_que_responde()

    assert leer_conversacion(agente, conexion, "general") == []


def test_el_mensaje_de_la_ia_dice_que_propone(conexion, contexto):
    """La web muestra el texto del mensaje: ahí tiene que estar qué se aprueba."""
    agente = agente_que_responde(pide_propuesta())

    resultado = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)

    assert resultado["propuesta"]["texto"] in resultado["respuesta"]


def test_al_volver_al_chat_la_propuesta_sigue_diciendo_que_propone(conexion, contexto):
    agente = agente_que_responde(pide_propuesta())
    propuesta = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)["propuesta"]

    ultimo = leer_conversacion(agente, conexion, "2026-12-09")[-1]

    assert propuesta["texto"] in ultimo["texto"]


def test_aprobar_manda_la_sesion_al_reloj(conexion, contexto):
    agente = agente_que_responde(pide_propuesta(), AIMessage("Listo."))
    propuesta = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)["propuesta"]
    reloj = RelojFalso()

    aprobar(agente, conexion, propuesta["id"], contexto, reloj)

    assert reloj.pedidos == ["create_workout", "schedule_workout"]


def test_si_garmin_falla_la_propuesta_sigue_pendiente_y_la_ia_no_confirma(conexion, contexto):
    agente = agente_que_responde(pide_propuesta(), AIMessage("Listo, ya está en tu reloj."))
    propuesta = conversar(agente, conexion, "2026-12-09", "¿Puedo apretar?", contexto)["propuesta"]

    with pytest.raises(ErrorGarmin):
        aprobar(agente, conexion, propuesta["id"], contexto, RelojFalso(caido=True))

    assert estado_de_la_propuesta(conexion, propuesta["id"]) == "pendiente"
    textos = [m["texto"] for m in leer_conversacion(agente, conexion, "2026-12-09")]
    assert "Listo, ya está en tu reloj." not in textos


@tool
def hora() -> str:
    """Devuelve la hora."""
    return "10:00"


def test_el_limite_de_herramientas_es_por_pregunta_no_por_chat(conexion, contexto):
    """El chat guarda su estado entre preguntas: el contador no puede arrastrarse."""

    def pide_hora(numero):
        return AIMessage("", tool_calls=[{"name": "hora", "args": {}, "id": f"llamada-{numero}"}])

    respuestas = [pide_hora(1), AIMessage("Son las 10."), pide_hora(2), AIMessage("Siguen las 10.")]
    modelo = ModeloFalso(messages=iter(respuestas))
    agente = construir_grafo(modelo, [hora], limite_de_herramientas=1, checkpointer=InMemorySaver())
    conversar(agente, conexion, "general", "¿Qué hora es?", contexto)

    segunda = conversar(agente, conexion, "general", "¿Y ahora?", contexto)

    assert segunda == {"respuesta": "Siguen las 10."}
