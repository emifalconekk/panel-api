from datetime import datetime

HORA_LIMITE = 21


def clima_del_dia(horas, ahora):
    if not horas:
        return None
    del_dia = [_como_dict(h) for h in horas if _fecha(h) == ahora.date()]
    return {"peorHora": _peor_hora(del_dia, ahora), "horas": del_dia}


def sensacion_peor_hora(clima):
    if clima is None or clima["peorHora"] is None:
        return None
    return clima["peorHora"]["sensacion"]


def _fecha(hora):
    return datetime.fromisoformat(hora.hora).date()


def _peor_hora(horas_del_dia, ahora):
    candidatas = [h for h in horas_del_dia if _para_correr(h, ahora)]
    return max(candidatas, key=lambda h: h["sensacion"], default=None)


def _para_correr(hora, ahora):
    if hora["sensacion"] is None:
        return False
    hora_del_dia = datetime.fromisoformat(hora["hora"]).hour
    return ahora.hour <= hora_del_dia <= HORA_LIMITE


def _como_dict(hora):
    return {
        "hora": hora.hora,
        "temperatura": hora.temperatura,
        "sensacion": hora.sensacion,
        "humedad": hora.humedad,
        "probLluvia": hora.prob_lluvia,
        "viento": hora.viento,
        "uv": hora.uv,
    }
