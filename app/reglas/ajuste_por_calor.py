SENSACION_SIN_AJUSTE = 15
SEGUNDOS_POR_GRADO = 2
TOPE_SEGUNDOS = 30


def segundos_extra_por_calor(sensacion):
    if sensacion is None:
        return 0
    exceso = max(0, sensacion - SENSACION_SIN_AJUSTE)
    return min(TOPE_SEGUNDOS, round(exceso * SEGUNDOS_POR_GRADO))
