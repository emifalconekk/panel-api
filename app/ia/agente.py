import os

from langchain_google_genai import ChatGoogleGenerativeAI

from app.ia.grafo import construir_grafo
from app.ia.herramientas import HERRAMIENTAS


def crear_modelo():
    # La clave no se pasa: la librería la lee sola de la variable GOOGLE_API_KEY.
    return ChatGoogleGenerativeAI(model=os.environ.get("GEMINI_MODELO", "gemini-3.5-flash-lite"))


def crear_agente(checkpointer=None):
    return construir_grafo(crear_modelo(), HERRAMIENTAS, checkpointer=checkpointer)
