import json
from datetime import date
from typing import Literal

from langchain_core.tools import tool
from langgraph.prebuilt import ToolRuntime
from langgraph.types import interrupt

from app.config import zona_por_defecto
from app.datos.repositorio import leer_actividades
from app.hoy.calcular import calcular_hoy
from app.ia.citas import fragmentos_del_turno
from app.ia.contexto import ContextoAgente
from app.rag.buscar import buscar_fragmentos
from app.reloj.sesion import describir, error_de_sesion


@tool
def datos_de_hoy(runtime: ToolRuntime[ContextoAgente]) -> str:
    """Devuelve el panel de hoy ya calculado: sueño, HRV, Body Battery, pasos, el veredicto
    del día con su razón, la sesión de running planeada (con ajuste por calor), el gimnasio
    que toca, la semana y el clima. Usala antes de opinar sobre cómo entrenar hoy."""
    contexto = runtime.context
    hoy = calcular_hoy(contexto.conexion, contexto.clima, contexto.ahora, *zona_por_defecto())
    return _como_json(hoy)


@tool
def actividad(fecha: str, runtime: ToolRuntime[ContextoAgente]) -> str:
    """Devuelve las actividades que registró el reloj en un día: tipo, distancia en km,
    duración en minutos, ritmo y pulso medio y máximo. Lista vacía si ese día no entrenó.

    Args:
        fecha: el día, en formato AAAA-MM-DD.
    """
    dia, error = _leer_fecha(fecha)
    if error:
        return error
    return _como_json(leer_actividades(runtime.context.conexion, dia))


@tool
def buscar_en_notas(consulta: str, runtime: ToolRuntime[ContextoAgente]) -> str:
    """Busca en las notas de entrenamiento de Emilio y en las reglas del panel: objetivo y
    marcas, semana tipo, sesiones de calidad, calor, sueño y marcadores, gimnasio y running,
    señales de carga, fallas del sensor y cómo hablarle. Usala antes de recomendar algo que
    dependa de cómo entrena él. Cada fragmento trae su número n: citalo como [n] al lado de
    lo que saques de él.

    Args:
        consulta: qué buscar, en palabras simples (por ejemplo, "correr con calor").
    """
    contexto = runtime.context
    vector = contexto.embeddings.embed_query(consulta)
    fragmentos = buscar_fragmentos(contexto.conexion, consulta, vector)
    # Sigue la numeración de las búsquedas anteriores del turno: cada [n] es único.
    anteriores = fragmentos_del_turno(runtime.state["messages"])
    numerados = [
        # El puntaje de RRF solo sirve para ordenar: el modelo no lo necesita.
        {"n": anteriores + n, **{c: f[c] for c in ("documento", "titulo", "texto")}}
        for n, f in enumerate(fragmentos, start=1)
    ]
    return _como_json(numerados)


def _leer_fecha(fecha):
    """(día, None) si la fecha es válida; (None, mensaje para el modelo) si no."""
    try:
        return date.fromisoformat(fecha), None
    except ValueError:
        return None, f"Fecha inválida: '{fecha}'. Usá el formato AAAA-MM-DD."


def _como_json(datos):
    # default=str: fechas y horas de la base no son serializables tal cual.
    return json.dumps(datos, ensure_ascii=False, default=str)


@tool
def proponer_cambio(
    fecha: str,
    tipo: Literal["continuo", "series"],
    ritmo: str,
    motivo: str,
    runtime: ToolRuntime[ContextoAgente],
    km: float | None = None,
    repeticiones: int | None = None,
    metros: int | None = None,
) -> str:
    """Propone cambiar una sesión de running. No cambia nada hasta que el usuario la
    apruebe; al aprobarla, la sesión se manda a su reloj. Usala cuando quieras subir la
    carga o cambiar una sesión. Solo running: el gimnasio no se propone.

    Args:
        fecha: el día de la sesión que cambia (no la fecha de hoy), en formato AAAA-MM-DD.
        tipo: "continuo" (rodaje o fondo a un ritmo) o "series" (pasadas con trote entre medio).
        ritmo: el ritmo objetivo en m:ss por km, por ejemplo "3:50".
        motivo: por qué conviene el cambio, con los datos que lo justifican.
        km: solo para continuo, la distancia total.
        repeticiones: solo para series, cuántas pasadas.
        metros: solo para series, los metros de cada pasada.
    """
    # Guardrail por código: una sesión pasada no se propone, ni siquiera llega a Emilio.
    dia, error = _leer_fecha(fecha)
    if error:
        return error
    if dia < runtime.context.ahora.date():
        return f"El {fecha} ya pasó: las sesiones pasadas son de solo consulta."
    campos = {"fecha": fecha, "tipo": tipo, "km": km, "repeticiones": repeticiones}
    campos |= {"metros": metros, "ritmo": ritmo, "motivo": motivo}
    sesion = {campo: valor for campo, valor in campos.items() if valor is not None}
    # Lo que no se puede armar como workout de Garmin vuelve al modelo para que lo corrija.
    error = error_de_sesion(sesion)
    if error:
        return error

    aprobado = interrupt(sesion)

    # Aprobar solo retoma el grafo después de mandar la sesión al reloj (app/chat/conversar.py).
    if aprobado:
        return f"El usuario aprobó {describir(sesion)} el {fecha}: ya está en su reloj."
    return f"El usuario rechazó {describir(sesion)} el {fecha}: la sesión queda como estaba."


HERRAMIENTAS = [datos_de_hoy, actividad, buscar_en_notas, proponer_cambio]
