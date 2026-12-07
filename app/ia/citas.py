import json
import re

from langchain_core.messages import HumanMessage, ToolMessage

# Una cita [n] con los espacios de adelante: al borrarla no queda "agua ." con espacio.
CITA = re.compile(r"\s*\[(\d+)\]")


def fragmentos_del_turno(mensajes):
    """Cuántos fragmentos trajo buscar_en_notas desde la última pregunta de Emilio."""
    return len(fragmentos_leidos(mensajes))


def fragmentos_leidos(mensajes):
    """Los fragmentos que trajo buscar_en_notas desde la última pregunta, en orden."""
    leidos = []
    for mensaje in reversed(mensajes):
        if isinstance(mensaje, HumanMessage):
            break
        if _es_busqueda_exitosa(mensaje):
            leidos = json.loads(mensaje.content) + leidos
    return leidos


def _es_busqueda_exitosa(mensaje):
    return (
        isinstance(mensaje, ToolMessage)
        and mensaje.name == "buscar_en_notas"
        and mensaje.status == "success"
    )


def verificar_citas(texto, cantidad):
    """Borra las citas [n] que no corresponden a un fragmento traído en el turno.

    Devuelve el texto limpio y los números de las citas válidas.
    """
    validas = []

    def dejar_o_borrar(cita):
        numero = int(cita.group(1))
        if 1 <= numero <= cantidad:
            validas.append(numero)
            return cita.group(0)
        return ""

    return CITA.sub(dejar_o_borrar, texto), validas
