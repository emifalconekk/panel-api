from app.garmin.cliente import ErrorGarmin
from app.reloj.sesion import entrenamiento_de_garmin


def mandar_al_reloj(cliente, sesion):
    """Crea el entrenamiento en Garmin y lo agenda el día de la sesión."""
    entrenamiento = entrenamiento_de_garmin(sesion)
    creado = cliente.llamar("create_workout", entrenamiento)
    try:
        cliente.llamar(
            "schedule_workout", {"workoutId": creado["workoutId"], "date": sesion["fecha"]}
        )
    except ErrorGarmin as error:
        # La clave del panel no puede borrar: queda en la biblioteca sin fecha.
        raise ErrorGarmin(
            f"Se creó '{entrenamiento['name']}' pero no se pudo agendar ({error}). "
            "Borralo a mano en Garmin Connect."
        ) from error
