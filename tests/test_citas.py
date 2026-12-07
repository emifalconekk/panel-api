import json

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.ia.citas import fragmentos_del_turno


def notas(cantidad, llamada="llamada-1"):
    fragmentos = [{"n": n, "texto": "..."} for n in range(1, cantidad + 1)]
    return ToolMessage(json.dumps(fragmentos), name="buscar_en_notas", tool_call_id=llamada)


def test_cuenta_los_fragmentos_de_todas_las_busquedas_del_turno():
    mensajes = [HumanMessage("¿Calor?"), notas(3), notas(2, "llamada-2")]

    assert fragmentos_del_turno(mensajes) == 5


def test_no_cuenta_los_de_preguntas_anteriores():
    mensajes = [
        HumanMessage("¿Calor?"),
        notas(3),
        AIMessage("Bajá el ritmo [1]."),
        HumanMessage("¿Y el sueño?"),
    ]

    assert fragmentos_del_turno(mensajes) == 0


def test_no_cuenta_otras_herramientas_ni_errores():
    mensajes = [
        HumanMessage("¿Cómo vengo?"),
        ToolMessage("[1, 2, 3]", name="actividad", tool_call_id="llamada-1"),
        ToolMessage(
            "Error: falló", name="buscar_en_notas", tool_call_id="llamada-2", status="error"
        ),
    ]

    assert fragmentos_del_turno(mensajes) == 0
