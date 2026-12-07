"""Lo que hace cada endpoint del chat con el agente. Cada chat es un thread de LangGraph."""

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

from app.datos.repositorio import (
    guardar_propuesta,
    leer_propuesta,
    marcar_propuesta,
    propuesta_pendiente,
)
from app.ia.trazas import configuracion_de_trazas
from app.reloj.mandar import mandar_al_reloj
from app.reloj.sesion import describir


class PropuestaInexistente(Exception):
    pass


def conversar(agente, conexion, chat_id, mensaje, contexto):
    pendiente = propuesta_pendiente(conexion, chat_id)
    if pendiente:
        # La guía no tiene "Rechazar": escribir otra cosa es seguir charlando.
        agente.invoke(Command(resume=False), _al_invocar(chat_id), context=contexto)
        marcar_propuesta(conexion, pendiente["id"], "rechazada")
    # El hilo guarda el estado entre preguntas: el límite de herramientas es por pregunta.
    pregunta = {"messages": [HumanMessage(mensaje)], "llamadas_a_herramientas": 0}
    salida = agente.invoke(pregunta, _al_invocar(chat_id), context=contexto)
    if "__interrupt__" not in salida:
        return {"respuesta": salida["messages"][-1].text}
    interrupcion = salida["__interrupt__"][0]
    guardar_propuesta(conexion, interrupcion.id, chat_id, interrupcion.value)
    propuesta = _propuesta(interrupcion.id, interrupcion.value)
    return {"respuesta": _texto_de_propuesta(propuesta), "propuesta": propuesta}


def aprobar(agente, conexion, propuesta_id, contexto, reloj):
    propuesta = leer_propuesta(conexion, propuesta_id)
    if propuesta is None or propuesta["estado"] != "pendiente":
        raise PropuestaInexistente(propuesta_id)
    # Primero el reloj: si Garmin falla, la propuesta sigue pendiente y la IA no confirma nada.
    mandar_al_reloj(reloj, propuesta["datos"])
    agente.invoke(Command(resume=True), _al_invocar(propuesta["chat_id"]), context=contexto)
    marcar_propuesta(conexion, propuesta_id, "aprobada")


def leer_conversacion(agente, conexion, chat_id):
    mensajes = agente.get_state(_hilo(chat_id)).values.get("messages", [])
    para_la_web = [burbuja for m in mensajes if (burbuja := _burbuja(m))]
    pendiente = propuesta_pendiente(conexion, chat_id)
    if pendiente:
        propuesta = _propuesta(pendiente["id"], pendiente["datos"])
        burbuja = {"autor": "ia", "texto": _texto_de_propuesta(propuesta), "propuesta": propuesta}
        para_la_web.append(burbuja)
    return para_la_web


def _hilo(chat_id):
    return {"configurable": {"thread_id": chat_id}}


def _al_invocar(chat_id):
    """El hilo del chat más las trazas de Langfuse, si están prendidas."""
    return {**_hilo(chat_id), **configuracion_de_trazas(chat_id)}


def _burbuja(mensaje):
    """Solo lo que se dijeron: sin pedidos de herramientas ni sus resultados."""
    if isinstance(mensaje, HumanMessage):
        return {"autor": "yo", "texto": mensaje.text}
    if isinstance(mensaje, AIMessage) and mensaje.text:
        return {"autor": "ia", "texto": mensaje.text}
    return None


def _propuesta(propuesta_id, sesion):
    texto = f"{sesion['fecha']}: {describir(sesion)}. {sesion['motivo']}"
    return {"id": propuesta_id, "texto": texto}


def _texto_de_propuesta(propuesta):
    # La web muestra el texto del mensaje: ahí tiene que estar qué se aprueba.
    return f"Te propongo un cambio. {propuesta['texto']} Si te parece bien, aprobalo."
