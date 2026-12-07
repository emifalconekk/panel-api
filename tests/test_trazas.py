"""Las trazas se prenden solo con claves de Langfuse; sin ellas la app anda igual."""

from datetime import datetime

from app.ia.trazas import configuracion_de_trazas
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage
from langfuse.langchain import CallbackHandler
from langgraph.checkpoint.memory import InMemorySaver

from app.chat import conversar as modulo_conversar
from app.ia.contexto import ContextoAgente
from app.ia.grafo import construir_grafo
from tests.falsos import ModeloFalso


def test_sin_claves_de_langfuse_no_agrega_nada(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)

    assert configuracion_de_trazas("general") == {}


def test_con_claves_cada_chat_es_una_sesion_de_langfuse(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-falsa")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-falsa")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")

    configuracion = configuracion_de_trazas("2026-12-09")

    assert isinstance(configuracion["callbacks"][0], CallbackHandler)
    assert configuracion["metadata"] == {"langfuse_session_id": "2026-12-09"}


class Espia(BaseCallbackHandler):
    """Anota qué recibe el callback, como lo haría el de Langfuse."""

    def __init__(self):
        self.sesiones = []

    def on_chain_start(self, serialized, inputs, *, metadata=None, **kwargs):
        self.sesiones.append((metadata or {}).get("langfuse_session_id"))


def test_conversar_le_pasa_las_trazas_al_agente(monkeypatch, conexion):
    espia = Espia()
    monkeypatch.setattr(
        modulo_conversar,
        "configuracion_de_trazas",
        lambda chat_id: {"callbacks": [espia], "metadata": {"langfuse_session_id": chat_id}},
    )
    modelo = ModeloFalso(messages=iter([AIMessage("Hoy toca pierna.")]))
    agente = construir_grafo(modelo, [], checkpointer=InMemorySaver())

    contexto = ContextoAgente(conexion=conexion, clima=None, ahora=datetime(2026, 12, 7, 10, 0))

    modulo_conversar.conversar(agente, conexion, "general", "¿Qué toca hoy?", contexto)

    assert espia.sesiones and set(espia.sesiones) == {"general"}
