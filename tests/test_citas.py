import json

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.ia.citas import fragmentos_del_turno, verificar_citas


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


# Criterios de verificar_citas (como GAI-20 del Reto): nunca una cita inventada.


def test_deja_las_citas_validas():
    texto = "Bajá el ritmo [1] y tomá agua con sal [2]."

    assert verificar_citas(texto, cantidad=2) == (texto, [1, 2])


def test_borra_las_citas_inventadas():
    texto = "Bajá el ritmo [1] y tomá agua con sal [7]."

    assert verificar_citas(texto, cantidad=2) == ("Bajá el ritmo [1] y tomá agua con sal.", [1])


def test_cero_no_es_una_cita_valida():
    assert verificar_citas("Dormí más [0].", cantidad=3) == ("Dormí más.", [])


def test_sin_citas_no_cambia_nada():
    assert verificar_citas("Salís a las 7.", cantidad=0) == ("Salís a las 7.", [])
