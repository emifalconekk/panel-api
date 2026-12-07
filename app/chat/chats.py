"""Los chats salen del plan de la semana: uno por sesión de running y uno general."""

from datetime import date, timedelta

from app.hoy.plan_semanal import running_del_dia
from app.ia.grafo import DIAS_DE_LA_SEMANA

GENERAL = {
    "id": "general",
    "titulo": "General",
    "subtitulo": "Preguntas sobre tu entrenamiento",
}


class ChatInexistente(Exception):
    pass


def listar_chats(hoy):
    lunes = hoy - timedelta(days=hoy.weekday())
    semana = [lunes + timedelta(days=n) for n in range(7)]
    return [GENERAL] + [_chat_de_sesion(dia) for dia in semana if running_del_dia(dia)]


def _chat_de_sesion(dia):
    sesion = running_del_dia(dia)
    nombre_del_dia = DIAS_DE_LA_SEMANA[dia.weekday()].capitalize()
    return {
        "id": dia.isoformat(),
        "titulo": sesion["titulo"],
        "subtitulo": f"{nombre_del_dia} {dia:%d/%m} · {sesion['detalle']}",
        "fecha": dia.isoformat(),
    }


def fecha_del_chat(chat_id):
    """None para el chat general; la fecha de la sesión para los demás."""
    if chat_id == GENERAL["id"]:
        return None
    try:
        return date.fromisoformat(chat_id)
    except ValueError as error:
        raise ChatInexistente(chat_id) from error


def modo_del_chat(chat_id, hoy):
    fecha = fecha_del_chat(chat_id)
    if fecha is None:
        return "general"
    # Regla 6 del proyecto: una sesión pasada es de solo consulta.
    return "consulta" if fecha < hoy else "ajuste"
