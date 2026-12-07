import json
from datetime import datetime

from langchain_core.messages import AIMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from app.datos.repositorio import guardar_actividad, guardar_metricas
from app.ia.contexto import ContextoAgente
from app.ia.herramientas import actividad, datos_de_hoy
from tests.filas import DIA, metricas
from tests.filas import actividad as fila_actividad


class ClimaSinPronostico:
    def pronostico_por_hora(self, latitud, longitud):
        return []


def ejecutar(herramienta, argumentos, conexion):
    """Corre la herramienta como lo hará el agente: dentro de un ToolNode, con el contexto."""
    grafo = StateGraph(MessagesState, context_schema=ContextoAgente)
    grafo.add_node("herramientas", ToolNode([herramienta]))
    grafo.add_edge(START, "herramientas")
    pedido = {"name": herramienta.name, "args": argumentos, "id": "llamada-1"}
    contexto = ContextoAgente(
        conexion=conexion, clima=ClimaSinPronostico(), ahora=datetime(2026, 12, 4, 10, 0)
    )
    salida = grafo.compile().invoke(
        {"messages": [AIMessage(content="", tool_calls=[pedido])]}, context=contexto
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
