from datetime import date


def fila_de_metricas(fecha, *, sueno, hrv, resumen, readiness):
    return {
        "fecha": fecha,
        "sueno_seg": _en(sueno, "dailySleepDTO", "sleepTimeSeconds"),
        "sueno_puntaje": _en(sueno, "dailySleepDTO", "sleepScores", "overall", "value"),
        "hrv_noche": _en(hrv, "hrvSummary", "lastNightAvg"),
        "hrv_rango_bajo": _en(hrv, "hrvSummary", "baseline", "balancedLow"),
        "hrv_rango_alto": _en(hrv, "hrvSummary", "baseline", "balancedUpper"),
        "hrv_estado": _en(hrv, "hrvSummary", "status"),
        "pulso_reposo": _en(resumen, "restingHeartRate"),
        "bateria_al_despertar": _en(resumen, "bodyBatteryAtWakeTime"),
        "bateria_actual": _en(resumen, "bodyBatteryMostRecentValue"),
        "pasos": _en(resumen, "totalSteps"),
        # El Forerunner 255 no calcula readiness: llega [] y es "sin dato".
        "readiness": readiness[0].get("score") if readiness else None,
        "crudo": {"sueno": sueno, "hrv": hrv, "resumen": resumen, "readiness": readiness},
    }


def fila_de_actividad(actividad):
    return {
        "id": actividad["activityId"],
        "fecha": date.fromisoformat(actividad["startLocal"][:10]),
        "inicio": actividad["startLocal"],
        "nombre": actividad["name"],
        "tipo": actividad["type"],
        "distancia_km": actividad.get("distanceKm"),
        "duracion_min": actividad.get("durationMin"),
        "ritmo": actividad.get("avgPace"),
        "fc_media": actividad.get("avgHR"),
        "fc_max": actividad.get("maxHR"),
        "crudo": actividad,
    }


def _en(datos, *camino):
    for clave in camino:
        if not isinstance(datos, dict):
            return None
        datos = datos.get(clave)
    return datos
