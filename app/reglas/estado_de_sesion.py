FRACCION_CUMPLIDA = 0.9
FRACCION_PARCIAL = 0.5


def estado_de_sesion(*, km_planeados, km_hechos, es_hoy):
    if km_hechos is None:
        return "pendiente" if es_hoy else "salteada"
    if km_planeados == 0:
        return "cumplida"
    fraccion = km_hechos / km_planeados
    if fraccion >= FRACCION_CUMPLIDA:
        return "cumplida"
    if fraccion >= FRACCION_PARCIAL:
        return "parcial"
    return "salteada"
