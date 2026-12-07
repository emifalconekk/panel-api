"""Le hace una pregunta al agente con Gemini y los datos reales, desde la terminal.

Uso: uv run --env-file .env python -m app.ia.probar "¿Cómo entreno hoy?"
"""

import os
import sys
from datetime import datetime

import psycopg
from langchain_core.messages import AIMessage, ToolMessage
from langfuse import get_client
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.clima.cliente import ClimaOpenMeteo
from app.config import url_postgres
from app.garmin.cliente import ClienteGarmin
from app.ia.agente import crear_agente
from app.ia.contexto import ContextoAgente
from app.ia.trazas import configuracion_de_trazas
from app.rag.indexar import crear_embeddings
from app.reloj.mandar import mandar_al_reloj

HILO = {
    "configurable": {"thread_id": "prueba-en-terminal"},
    **configuracion_de_trazas("prueba-en-terminal"),
}


def _reloj():
    return ClienteGarmin(os.environ["GARMIN_WORKER_URL"], os.environ["GARMIN_WORKER_KEY"])


def mostrar(mensajes):
    for mensaje in mensajes:
        if isinstance(mensaje, AIMessage) and mensaje.tool_calls:
            for pedido in mensaje.tool_calls:
                print(f"→ usa {pedido['name']}({pedido['args']})")
        elif isinstance(mensaje, ToolMessage):
            print(f"← {mensaje.name} devolvió {len(mensaje.content)} caracteres")
        elif isinstance(mensaje, AIMessage):
            print(f"\nIA: {mensaje.text}")


def preguntar(pregunta):
    agente = crear_agente(checkpointer=InMemorySaver())
    with psycopg.connect(url_postgres(), autocommit=True) as conexion:
        contexto = ContextoAgente(
            conexion=conexion,
            clima=ClimaOpenMeteo(),
            ahora=datetime.now(),
            embeddings=crear_embeddings(),
        )
        salida = agente.invoke({"messages": [("user", pregunta)]}, HILO, context=contexto)
        vistos = 1
        while "__interrupt__" in salida:
            mostrar(salida["messages"][vistos:])
            vistos = len(salida["messages"])
            sesion = salida["__interrupt__"][0].value
            print(f"\nPropuesta: {sesion}")
            aprobado = input("¿Aprobás y la mando al reloj? (s/n): ").strip().lower() == "s"
            if aprobado:
                # Como la API: primero el reloj, así la IA confirma solo lo que se mandó.
                mandar_al_reloj(_reloj(), sesion)
            salida = agente.invoke(Command(resume=aprobado), HILO, context=contexto)
        mostrar(salida["messages"][vistos:])
    if "callbacks" in HILO:
        # La terminal se cierra enseguida: sin esto las trazas pendientes no llegan.
        get_client().flush()


if __name__ == "__main__":
    preguntar(sys.argv[1] if len(sys.argv) > 1 else "¿Cómo entreno hoy?")
