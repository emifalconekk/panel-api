"""La evaluación con Ragas, sin Ragas ni Gemini: el set de preguntas y cómo se arma cada muestra."""

import json
import os

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.ia.citas import fragmentos_leidos
from app.ia.evaluar import cargar_preguntas, juez, muestra

CALOR = {"n": 1, "documento": "notas", "titulo": "Calor", "texto": "Agua con sal."}
SUENO = {"n": 2, "documento": "notas", "titulo": "Sueño", "texto": "Duerme 5 a 6 h."}


def busqueda(*fragmentos, llamada="llamada-1"):
    return ToolMessage(json.dumps(list(fragmentos)), name="buscar_en_notas", tool_call_id=llamada)


def test_cada_pregunta_del_set_trae_su_respuesta_esperada():
    preguntas = cargar_preguntas()

    assert len(preguntas) >= 8
    assert all(p["pregunta"].strip() and p["referencia"].strip() for p in preguntas)


def test_los_fragmentos_leidos_son_solo_los_del_ultimo_turno():
    mensajes = [
        HumanMessage("¿Cómo duermo?"),
        busqueda(SUENO),
        AIMessage("Poco [1]."),
        HumanMessage("¿Y con calor?"),
        busqueda(CALOR, llamada="llamada-2"),
    ]

    assert fragmentos_leidos(mensajes) == [CALOR]


def test_la_muestra_junta_pregunta_respuesta_fragmentos_y_referencia():
    mensajes = [
        HumanMessage("¿Qué hago después de correr con calor?"),
        AIMessage("", tool_calls=[{"name": "buscar_en_notas", "args": {}, "id": "llamada-1"}]),
        busqueda(CALOR),
        AIMessage("Agua con sal [1]."),
    ]

    resultado = muestra("Agua con sal o bebida deportiva.", mensajes)

    assert resultado == {
        "user_input": "¿Qué hago después de correr con calor?",
        "response": "Agua con sal [1].",
        "retrieved_contexts": ["Calor: Agua con sal."],
        "reference": "Agua con sal o bebida deportiva.",
    }


def test_si_no_busco_en_las_notas_la_muestra_no_tiene_fragmentos():
    mensajes = [HumanMessage("¿Cuánto peso en sentadilla?"), AIMessage("Eso es de openGym.")]

    assert muestra("No da pesos.", mensajes)["retrieved_contexts"] == []


def test_el_juez_pide_las_respuestas_de_a_una(monkeypatch):
    """Gemini rechaza varios candidatos en una llamada ("Multiple candidates is not enabled")."""
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-falsa")

    assert juez().bypass_n


def test_ragas_no_manda_datos_de_uso():
    assert os.environ["RAGAS_DO_NOT_TRACK"] == "true"
