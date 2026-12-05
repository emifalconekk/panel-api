from datetime import timedelta

from app.hoy.clima_del_dia import clima_del_dia, sensacion_peor_hora
from app.hoy.plan_semanal import gimnasio_del_dia, running_del_dia
from app.reglas.ajuste_por_calor import segundos_extra_por_calor
from app.reglas.estado_de_sesion import estado_de_sesion
from app.reglas.veredicto import veredicto

DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")


def armar_hoy(*, ahora, metricas, km_por_dia, horas_clima):
    hoy = ahora.date()
    running = running_del_dia(hoy)
    clima = clima_del_dia(horas_clima, ahora)
    segundos_calor = _segundos_de_calor(running, clima)
    return {
        "fecha": hoy.isoformat(),
        "estado": _estado(metricas),
        "veredicto": veredicto(
            metricas, corre_hoy=running is not None, segundos_calor=segundos_calor
        ),
        "sesion": _sesion(running, segundos_calor),
        "gimnasio": gimnasio_del_dia(hoy),
        "semana": _semana(hoy, km_por_dia),
        "clima": clima,
    }


def _segundos_de_calor(running, clima):
    # Solo la parte rápida de una sesión de calidad se ajusta; el rodaje suave no.
    if running is None or not running["calidad"]:
        return 0
    return segundos_extra_por_calor(sensacion_peor_hora(clima))


def _estado(metricas):
    if metricas is None:
        return dict.fromkeys(("sueno", "hrv", "hrvRango", "bateria", "readiness", "pasos"))
    return {
        "sueno": {"puntaje": metricas["sueno_puntaje"], "segundos": metricas["sueno_seg"]},
        "hrv": metricas["hrv_noche"],
        "hrvRango": [metricas["hrv_rango_bajo"], metricas["hrv_rango_alto"]],
        "bateria": metricas["bateria_al_despertar"],
        "readiness": metricas["readiness"],
        "pasos": metricas["pasos"],
    }


def _sesion(running, segundos_calor):
    if running is None:
        return None
    sesion = {k: running[k] for k in ("titulo", "detalle", "pasos")}
    if segundos_calor > 0:
        sesion["ajuste"] = _ajuste(running["ritmo_rapido_seg"], segundos_calor)
    return sesion


def _ajuste(ritmo_seg, segundos_calor):
    return {
        "segundosPorKm": segundos_calor,
        "ritmoOriginal": _ritmo(ritmo_seg),
        "ritmoAjustado": _ritmo(ritmo_seg + segundos_calor),
    }


def _ritmo(segundos):
    return f"{segundos // 60}:{segundos % 60:02d}"


def _semana(hoy, km_por_dia):
    lunes = hoy - timedelta(days=hoy.weekday())
    fechas = [lunes + timedelta(days=i) for i in range(7)]
    return [_dia_de_semana(fecha, hoy, km_por_dia) for fecha in fechas]


def _dia_de_semana(fecha, hoy, km_por_dia):
    running = running_del_dia(fecha)
    gimnasio = gimnasio_del_dia(fecha)
    return {
        "dia": DIAS[fecha.weekday()],
        "tipo": _tipo(running, gimnasio),
        "estado": _estado_del_dia(fecha, hoy, running, km_por_dia),
    }


def _tipo(running, gimnasio):
    if running and gimnasio:
        return "doble"
    return "running" if running else "gimnasio"


def _estado_del_dia(fecha, hoy, running, km_por_dia):
    if running is None or fecha > hoy:
        return None
    return estado_de_sesion(
        km_planeados=running["km"], km_hechos=km_por_dia.get(fecha), es_hoy=fecha == hoy
    )
