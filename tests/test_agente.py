from langgraph.checkpoint.memory import InMemorySaver

from app.ia.agente import crear_agente, crear_modelo


def test_el_modelo_sale_de_la_variable_de_entorno(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("GEMINI_MODELO", "gemini-de-prueba")

    assert crear_modelo().model == "gemini-de-prueba"


def test_sin_variable_usa_gemini_flash_lite(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    monkeypatch.delenv("GEMINI_MODELO", raising=False)

    assert crear_modelo().model == "gemini-3.5-flash-lite"


def test_el_agente_tiene_las_cuatro_herramientas(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")

    agente = crear_agente(checkpointer=InMemorySaver())

    herramientas = agente.get_graph().nodes["herramientas"].data.tools_by_name
    assert set(herramientas) == {"datos_de_hoy", "actividad", "buscar_en_notas", "proponer_cambio"}
