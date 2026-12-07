import json
from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from app.datos.repositorio import guardar_actividad, guardar_metricas
from app.ia.contexto import ContextoAgente
from app.ia.herramientas import actividad, buscar_en_notas, datos_de_hoy
from app.rag.indexar import indexar
from tests.falsos import EmbeddingsFalsos, vector
from tests.filas import DIA, metricas
from tests.filas import actividad as fila_actividad


class ClimaSinPronostico:
    def pronostico_por_hora(self, latitud, longitud):
        return []


def ejecutar(herramienta, argumentos, conexion, embeddings=None, mensajes_previos=()):
    """Corre la herramienta como lo hará el agente: dentro de un ToolNode, con el contexto.
    `mensajes_previos` simula lo que ya pasó en la conversación."""
    grafo = StateGraph(MessagesState, context_schema=ContextoAgente)
    grafo.add_node("herramientas", ToolNode([herramienta]))
    grafo.add_edge(START, "herramientas")
    pedido = {"name": herramienta.name, "args": argumentos, "id": "llamada-1"}
    contexto = ContextoAgente(
        conexion=conexion,
        clima=ClimaSinPronostico(),
        ahora=datetime(2026, 12, 4, 10, 0),
        embeddings=embeddings,
    )
    salida = grafo.compile().invoke(
        {"messages": [*mensajes_previos, AIMessage(content="", tool_calls=[pedido])]},
        context=contexto,
    )
    return salida["messages"][-1].content


def test_el_modelo_solo_ve_los_argumentos_que_le_tocan():
    assert list(actividad.tool_call_schema.model_json_schema()["properties"]) == ["fecha"]
    assert datos_de_hoy.tool_call_schema.model_json_schema()["properties"] == {}


def test_actividad_devuelve_las_del_dia(conexion):
    guardar_actividad(conexion, fila_actividad(1, DIA, km=7.0))

    actividades = json.loads(ejecutar(actividad, {"fecha": "2026-12-04"}, conexion))

    assert len(actividades) == 1
    assert actividades[0]["distancia_km"] == 7.0


def test_actividad_sin_datos_devuelve_lista_vacia(conexion):
    assert json.loads(ejecutar(actividad, {"fecha": "2026-12-04"}, conexion)) == []


def test_actividad_con_fecha_invalida_le_explica_el_formato_al_modelo(conexion):
    assert "AAAA-MM-DD" in ejecutar(actividad, {"fecha": "ayer"}, conexion)


def test_datos_de_hoy_trae_el_veredicto_ya_calculado(conexion):
    guardar_metricas(conexion, metricas())

    hoy = json.loads(ejecutar(datos_de_hoy, {}, conexion))

    assert hoy["fecha"] == "2026-12-04"
    assert {"nivel", "titulo", "razon"} <= set(hoy["veredicto"])


def test_buscar_en_notas_solo_le_pide_la_consulta_al_modelo():
    assert list(buscar_en_notas.tool_call_schema.model_json_schema()["properties"]) == ["consulta"]


def indexar_calor_y_sueno(conexion, carpeta):
    (carpeta / "notas.md").write_text(
        "## Calor\nLa FC sube con calor.\n\n## Sueño\nDormir 7 h.", encoding="utf-8"
    )
    embeddings = EmbeddingsFalsos(
        {"Calor\nLa FC sube con calor.": vector(1), "bochorno": vector(1)}
    )
    indexar(conexion, carpeta, embeddings)
    return embeddings


def test_buscar_en_notas_devuelve_el_fragmento_con_su_seccion(conexion, tmp_path):
    embeddings = indexar_calor_y_sueno(conexion, tmp_path)

    consulta = {"consulta": "bochorno"}
    fragmentos = json.loads(ejecutar(buscar_en_notas, consulta, conexion, embeddings))

    assert fragmentos[0] == {
        "n": 1,
        "documento": "notas.md",
        "titulo": "Calor",
        "texto": "La FC sube con calor.",
    }


def test_la_segunda_busqueda_del_turno_sigue_la_numeracion(conexion, tmp_path):
    embeddings = indexar_calor_y_sueno(conexion, tmp_path)
    primera_busqueda = [{"n": 1}, {"n": 2}]
    previos = [
        HumanMessage("¿Calor y sueño?"),
        ToolMessage(json.dumps(primera_busqueda), name="buscar_en_notas", tool_call_id="previa"),
    ]

    consulta = {"consulta": "bochorno"}
    fragmentos = json.loads(ejecutar(buscar_en_notas, consulta, conexion, embeddings, previos))

    assert [fragmento["n"] for fragmento in fragmentos] == [3, 4]
