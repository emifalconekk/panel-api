from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langchain_google_genai.chat_models import GoogleGenerativeAIError
from langgraph.checkpoint.memory import InMemorySaver

from app.chat.rutas import obtener_agente, obtener_embeddings, obtener_reloj
from app.hoy.rutas import obtener_ahora, obtener_clima, obtener_conexion
from app.ia.grafo import construir_grafo
from app.ia.herramientas import proponer_cambio
from app.main import app
from tests.falsos import EmbeddingsFalsos, ModeloFalso, RelojFalso

CAMBIO = {
    "fecha": "2026-12-09",
    "tipo": "series",
    "repeticiones": 6,
    "metros": 800,
    "ritmo": "3:50",
    "motivo": "HRV estable",
}


class AgenteSinIA:
    """Como si Gemini estuviera caído o sin cuota."""

    def invoke(self, *args, **kwargs):
        raise GoogleGenerativeAIError("cuota agotada")


def cliente_con(conexion, agente, reloj=None):
    app.dependency_overrides[obtener_conexion] = lambda: conexion
    app.dependency_overrides[obtener_clima] = lambda: None
    app.dependency_overrides[obtener_ahora] = lambda: datetime(2026, 12, 7, 10, 0)
    app.dependency_overrides[obtener_embeddings] = EmbeddingsFalsos
    app.dependency_overrides[obtener_agente] = lambda: agente
    app.dependency_overrides[obtener_reloj] = lambda: reloj or RelojFalso()
    return TestClient(app)


def agente_que_responde(*respuestas):
    modelo = ModeloFalso(messages=iter(respuestas))
    return construir_grafo(modelo, [proponer_cambio], checkpointer=InMemorySaver())


@pytest.fixture(autouse=True)
def limpiar_overrides():
    yield
    app.dependency_overrides.clear()


def test_lista_los_chats_de_la_semana(conexion):
    cliente = cliente_con(conexion, agente_que_responde())

    chats = cliente.get("/chats").json()

    assert chats[0]["id"] == "general"
    assert {"id", "titulo", "subtitulo", "fecha"} <= set(chats[1])


def test_charla_y_despues_muestra_la_conversacion(conexion):
    cliente = cliente_con(conexion, agente_que_responde(AIMessage("Hoy toca pierna.")))

    enviado = cliente.post("/chats/general", json={"mensaje": "¿Qué toca hoy?"})
    leido = cliente.get("/chats/general")

    assert enviado.json() == {"respuesta": "Hoy toca pierna."}
    assert leido.json() == {
        "id": "general",
        "modo": "general",
        "mensajes": [
            {"autor": "yo", "texto": "¿Qué toca hoy?"},
            {"autor": "ia", "texto": "Hoy toca pierna."},
        ],
    }


def test_una_sesion_pasada_se_abre_en_modo_consulta(conexion):
    cliente = cliente_con(conexion, agente_que_responde())

    assert cliente.get("/chats/2026-12-05").json()["modo"] == "consulta"


def test_propone_y_se_aprueba(conexion):
    pedido = {"name": "proponer_cambio", "args": CAMBIO, "id": "llamada-1"}
    agente = agente_que_responde(AIMessage("", tool_calls=[pedido]), AIMessage("Hecho."))
    cliente = cliente_con(conexion, agente)

    propuesta_id = cliente.post("/chats/2026-12-09", json={"mensaje": "¿Aprieto?"}).json()[
        "propuesta"
    ]["id"]
    aprobada = cliente.post(f"/propuestas/{propuesta_id}/aprobar")

    # JSON y no 204 vacío: la web lee el cuerpo de todas las respuestas.
    assert aprobada.json() == {"id": propuesta_id, "estado": "aprobada"}
    assert cliente.get("/chats/2026-12-09").json()["mensajes"][-1]["texto"] == "Hecho."


def test_aprobar_una_propuesta_que_no_existe_da_404(conexion):
    cliente = cliente_con(conexion, agente_que_responde())

    assert cliente.post("/propuestas/no-existe/aprobar").status_code == 404


def test_un_chat_que_no_existe_da_404(conexion):
    cliente = cliente_con(conexion, agente_que_responde())

    assert cliente.get("/chats/cualquier-cosa").status_code == 404
    assert cliente.post("/chats/cualquier-cosa", json={"mensaje": "hola"}).status_code == 404


def test_un_mensaje_vacio_da_422(conexion):
    cliente = cliente_con(conexion, agente_que_responde())

    assert cliente.post("/chats/general", json={"mensaje": ""}).status_code == 422


def test_si_la_ia_no_esta_disponible_da_503(conexion):
    cliente = cliente_con(conexion, AgenteSinIA())

    respuesta = cliente.post("/chats/general", json={"mensaje": "hola"})

    assert respuesta.status_code == 503


def test_si_garmin_falla_aprobar_da_502_y_la_propuesta_sigue_pendiente(conexion):
    pedido = {"name": "proponer_cambio", "args": CAMBIO, "id": "llamada-1"}
    agente = agente_que_responde(AIMessage("", tool_calls=[pedido]))
    cliente = cliente_con(conexion, agente, RelojFalso(caido=True))
    propuesta_id = cliente.post("/chats/2026-12-09", json={"mensaje": "¿Aprieto?"}).json()[
        "propuesta"
    ]["id"]

    respuesta = cliente.post(f"/propuestas/{propuesta_id}/aprobar")

    assert respuesta.status_code == 502
    assert "reloj" in respuesta.json()["detail"]
    mensajes = cliente.get("/chats/2026-12-09").json()["mensajes"]
    assert mensajes[-1]["propuesta"]["id"] == propuesta_id
