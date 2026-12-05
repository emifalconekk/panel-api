from datetime import date

DIA = date(2026, 12, 4)


def metricas(**cambios):
    fila = {
        "fecha": DIA,
        "sueno_seg": 26700,
        "sueno_puntaje": 81,
        "hrv_noche": 58,
        "hrv_rango_bajo": 50,
        "hrv_rango_alto": 70,
        "hrv_estado": "BALANCED",
        "pulso_reposo": 48,
        "bateria_al_despertar": 82,
        "bateria_actual": 70,
        "pasos": 3420,
        "readiness": None,
        "crudo": {},
    }
    return {**fila, **cambios}


def actividad(id, fecha, tipo="running", km=5.0):
    return {
        "id": id,
        "fecha": fecha,
        "inicio": f"{fecha} 07:00:00",
        "nombre": "Salida",
        "tipo": tipo,
        "distancia_km": km,
        "duracion_min": 30.0,
        "ritmo": "5:30",
        "fc_media": 150,
        "fc_max": 170,
        "crudo": {},
    }
