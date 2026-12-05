# Índice 0 = lunes, como date.weekday(). Los pesos del gimnasio no van: los resuelve openGym.
_SUAVE = {
    "titulo": "Rodaje suave 7 km",
    "detalle": "@ 5:20/km",
    "km": 7,
    "calidad": False,
    "pasos": ["7 km @ 5:20/km, conversacional"],
    "ritmo_rapido_seg": None,
}
_CALIDAD = {
    "titulo": "Series 6×800 m",
    "detalle": "@ 3:50/km · rec 2' trote · ~9 km",
    "km": 9,
    "calidad": True,
    "pasos": [
        "Calentamiento 2 km @ 5:30/km",
        "4 aceleraciones de 20 s",
        "6 × 800 m @ 3:50/km",
        "2 min trotando entre pasadas",
        "Enfriamiento 1,5 km suave",
    ],
    "ritmo_rapido_seg": 230,
}
_LARGO = {
    "titulo": "Running 10 km",
    "detalle": "@ 5:05/km",
    "km": 10,
    "calidad": False,
    "pasos": ["10 km @ 5:05/km"],
    "ritmo_rapido_seg": None,
}
_RUNNING = (None, None, _CALIDAD, _SUAVE, None, _LARGO, _SUAVE)

_PUSH = {"rutina": "Push", "ejercicios": ["Press banca", "Press militar"]}
_PULL = {"rutina": "Pull", "ejercicios": ["Remo con barra", "Dominadas"]}
_PIERNA = {
    "rutina": "Pierna",
    "ejercicios": ["Sentadilla", "Peso muerto rumano", "Zancadas", "Gemelos"],
}
_GIMNASIO = (_PIERNA, _PULL, None, _PUSH, _PULL, None, _PUSH)


def running_del_dia(fecha):
    return _RUNNING[fecha.weekday()]


def gimnasio_del_dia(fecha):
    return _GIMNASIO[fecha.weekday()]
