"""Una sesión de running propuesta por la IA, en campos: de ahí salen su texto y su workout."""

import re

RITMO = re.compile(r"^\d{1,2}:[0-5]\d$")
# Como las series del plan semanal: entrada en calor, pasadas con trote y enfriamiento.
ENTRADA_EN_CALOR_M = 2000
ENFRIAMIENTO_M = 1500
TROTE_ENTRE_PASADAS_S = 120
# El reloj avisa si el ritmo se va más de 5 s/km para cualquier lado.
TOLERANCIA_DE_RITMO_S = 5


def error_de_sesion(sesion):
    """Qué le falta a la sesión para poder mandarse al reloj, o None si está completa."""
    if sesion.get("tipo") not in ("continuo", "series"):
        return "El tipo tiene que ser 'continuo' o 'series'."
    if not RITMO.match(str(sesion.get("ritmo"))):
        return "El ritmo va en formato m:ss por km, por ejemplo '3:50'."
    if sesion["tipo"] == "continuo" and not _positivo(sesion.get("km")):
        return "Un continuo necesita km mayor a 0."
    for campo in ("repeticiones", "metros"):
        if sesion["tipo"] == "series" and not _positivo(sesion.get(campo)):
            return f"Unas series necesitan {campo} mayor a 0."
    return None


def describir(sesion):
    if sesion["tipo"] == "series":
        trote = TROTE_ENTRE_PASADAS_S // 60
        return f"{_nombre(sesion)} @ {sesion['ritmo']}/km, con {trote}' de trote entre pasadas"
    return f"{_nombre(sesion)} @ {sesion['ritmo']}/km"


def entrenamiento_de_garmin(sesion):
    return {
        "name": f"Panel · {_nombre(sesion)}",
        "sport": "running",
        "description": sesion["motivo"],
        "steps": _pasos(sesion),
    }


def _nombre(sesion):
    if sesion["tipo"] == "series":
        return f"{sesion['repeticiones']} × {sesion['metros']} m"
    return f"{sesion['km']:g} km"


def _pasos(sesion):
    if sesion["tipo"] == "continuo":
        return [_tramo(round(sesion["km"] * 1000), sesion["ritmo"])]
    pasada = [
        _tramo(sesion["metros"], sesion["ritmo"]),
        {"type": "recovery", "seconds": TROTE_ENTRE_PASADAS_S},
    ]
    return [
        {"type": "warmup", "meters": ENTRADA_EN_CALOR_M},
        {"type": "repeat", "iterations": sesion["repeticiones"], "steps": pasada},
        {"type": "cooldown", "meters": ENFRIAMIENTO_M},
    ]


def _tramo(metros, ritmo):
    objetivo = {
        "type": "pace",
        "min": _ritmo_mas(ritmo, -TOLERANCIA_DE_RITMO_S),
        "max": _ritmo_mas(ritmo, TOLERANCIA_DE_RITMO_S),
    }
    return {"type": "interval", "meters": metros, "target": objetivo}


def _ritmo_mas(ritmo, segundos):
    minutos, seg = map(int, ritmo.split(":"))
    total = minutos * 60 + seg + segundos
    return f"{total // 60}:{total % 60:02d}"


def _positivo(valor):
    return isinstance(valor, (int, float)) and valor > 0
