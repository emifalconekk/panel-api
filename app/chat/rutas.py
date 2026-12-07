import os
from datetime import datetime
from functools import cache
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from google.genai.errors import APIError
from langchain_google_genai.chat_models import GoogleGenerativeAIError
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from app.chat.chats import ChatInexistente, fecha_del_chat, listar_chats, modo_del_chat
from app.chat.conversar import PropuestaInexistente, aprobar, conversar, leer_conversacion
from app.clima.cliente import ClimaOpenMeteo
from app.config import url_postgres
from app.garmin.cliente import ClienteGarmin, ErrorGarmin
from app.hoy.rutas import obtener_ahora, obtener_clima, obtener_conexion
from app.ia.agente import crear_agente
from app.ia.contexto import ContextoAgente
from app.rag.indexar import crear_embeddings

router = APIRouter()

Conexion = Annotated[psycopg.Connection, Depends(obtener_conexion)]
Clima = Annotated[ClimaOpenMeteo, Depends(obtener_clima)]
Ahora = Annotated[datetime, Depends(obtener_ahora)]
# Errores de Gemini: sin clave, sin cuota o caído.
IA_NO_DISPONIBLE = (GoogleGenerativeAIError, APIError)


@cache
def obtener_agente():
    """Uno solo para toda la API: el historial de cada chat queda guardado en Postgres."""
    conexion = psycopg.connect(
        url_postgres(), autocommit=True, prepare_threshold=0, row_factory=dict_row
    )
    checkpointer = PostgresSaver(conexion)
    checkpointer.setup()
    return crear_agente(checkpointer=checkpointer)


def obtener_embeddings():
    return crear_embeddings()


def obtener_reloj():
    return ClienteGarmin(os.environ["GARMIN_WORKER_URL"], os.environ["GARMIN_WORKER_KEY"])


Agente = Annotated[object, Depends(obtener_agente)]


class Mensaje(BaseModel):
    mensaje: str = Field(min_length=1)


@router.get("/chats")
def chats(ahora: Ahora):
    return listar_chats(ahora.date())


@router.get("/chats/{chat_id}")
def conversacion(chat_id: str, agente: Agente, conexion: Conexion, ahora: Ahora):
    modo = _o_404(modo_del_chat, chat_id, ahora.date())
    return {"id": chat_id, "modo": modo, "mensajes": leer_conversacion(agente, conexion, chat_id)}


@router.post("/chats/{chat_id}")
def enviar(
    chat_id: str,
    cuerpo: Mensaje,
    agente: Agente,
    conexion: Conexion,
    clima: Clima,
    ahora: Ahora,
    embeddings=Depends(obtener_embeddings),
):
    sesion = _o_404(fecha_del_chat, chat_id)
    contexto = ContextoAgente(conexion, clima, ahora, embeddings, sesion)
    try:
        return conversar(agente, conexion, chat_id, cuerpo.mensaje, contexto)
    except IA_NO_DISPONIBLE as error:
        raise HTTPException(503, "La IA no está disponible ahora") from error


@router.post("/propuestas/{propuesta_id}/aprobar")
def aprobar_propuesta(
    propuesta_id: str,
    agente: Agente,
    conexion: Conexion,
    clima: Clima,
    ahora: Ahora,
    embeddings=Depends(obtener_embeddings),
    reloj=Depends(obtener_reloj),
):
    contexto = ContextoAgente(conexion, clima, ahora, embeddings)
    try:
        aprobar(agente, conexion, propuesta_id, contexto, reloj)
    except PropuestaInexistente as error:
        raise HTTPException(404, "No hay una propuesta pendiente con ese id") from error
    except ErrorGarmin as error:
        raise HTTPException(502, f"No se pudo mandar al reloj: {error}") from error
    except IA_NO_DISPONIBLE as error:
        raise HTTPException(503, "La IA no está disponible ahora") from error
    return {"id": propuesta_id, "estado": "aprobada"}


def _o_404(funcion, chat_id, *resto):
    try:
        return funcion(chat_id, *resto)
    except ChatInexistente as error:
        raise HTTPException(404, "No existe ese chat") from error
