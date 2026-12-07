import json

from langchain_core.messages import HumanMessage, ToolMessage


def fragmentos_del_turno(mensajes):
    """Cuántos fragmentos trajo buscar_en_notas desde la última pregunta de Emilio."""
    total = 0
    for mensaje in reversed(mensajes):
        if isinstance(mensaje, HumanMessage):
            break
        if _es_busqueda_exitosa(mensaje):
            total += len(json.loads(mensaje.content))
    return total


def _es_busqueda_exitosa(mensaje):
    return (
        isinstance(mensaje, ToolMessage)
        and mensaje.name == "buscar_en_notas"
        and mensaje.status == "success"
    )
