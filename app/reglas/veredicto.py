SUENO_MINIMO = 60
BATERIA_MINIMA = 35
READINESS_MINIMA = 40

TITULO_GO = "Dale como está planeado"
TITULO_AJUSTE = "Dale, con un ajuste"


def veredicto(metricas, *, corre_hoy, segundos_calor):
    if metricas is None:
        return _sin_datos()
    if not corre_hoy:
        return {"nivel": "sin_running", "titulo": "Hoy no corrés", "razon": "No hay running hoy."}
    motivos = _motivos_de_ajuste(metricas, segundos_calor)
    if not motivos:
        return {"nivel": "go", "titulo": TITULO_GO, "razon": "Todo dentro de tu rango normal."}
    return {"nivel": "ajuste", "titulo": TITULO_AJUSTE, "razon": _frase(motivos)}


def _sin_datos():
    return {
        "nivel": "sin_datos",
        "titulo": "Sin datos de hoy",
        "razon": "Tu reloj todavía no sincronizó. Te muestro el plan sin ajustar.",
    }


def _motivos_de_ajuste(metricas, segundos_calor):
    motivos = []
    if _bajo(metricas["hrv_noche"], metricas["hrv_rango_bajo"]):
        motivos.append("la HRV está bajo tu rango")
    if _bajo(metricas["sueno_puntaje"], SUENO_MINIMO):
        motivos.append("el sueño fue bajo")
    if _bajo(metricas["bateria_al_despertar"], BATERIA_MINIMA):
        motivos.append("la batería está baja")
    if _bajo(metricas["readiness"], READINESS_MINIMA):
        motivos.append("la readiness está baja")
    if segundos_calor > 0:
        motivos.append("ajusto el ritmo por calor")
    return motivos


def _bajo(valor, minimo):
    return valor is not None and minimo is not None and valor < minimo


def _frase(motivos):
    frase = ", ".join(motivos)
    return frase[0].upper() + frase[1:] + "."
