from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.garmin.cliente import ErrorGarmin
from app.rag.indexar import DIMENSIONES


def vector(eje):
    """Vector con un 1 en `eje`: dos textos con el mismo eje son idénticos para el coseno."""
    valores = [0.0] * DIMENSIONES
    valores[eje] = 1.0
    return valores


class EmbeddingsFalsos:
    """Cada texto recibe el vector que el test elige; los demás, el eje 0."""

    def __init__(self, vectores=None):
        self.vectores = vectores or {}

    def embed_documents(self, textos):
        return [self.embed_query(texto) for texto in textos]

    def embed_query(self, texto):
        return self.vectores.get(texto, vector(0))


class ModeloFalso(GenericFakeChatModel):
    """Devuelve en orden las respuestas que le damos. bind_tools no cambia nada.
    Guarda en `recibidos` los mensajes de cada llamada, para ver qué le llegó al modelo."""

    recibidos: list = []

    def bind_tools(self, herramientas, **kwargs):
        return self

    def invoke(self, mensajes, *args, **kwargs):
        self.recibidos.append(mensajes)
        return super().invoke(mensajes, *args, **kwargs)


class RelojFalso:
    """El Worker de Garmin en memoria: anota qué se le pide; con caido=True, falla."""

    def __init__(self, caido=False):
        self.caido = caido
        self.pedidos = []

    def llamar(self, herramienta, argumentos):
        if self.caido:
            raise ErrorGarmin("Garmin no responde")
        self.pedidos.append(herramienta)
        return {"workoutId": 1}
