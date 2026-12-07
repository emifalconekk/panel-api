from langchain_core.language_models.fake_chat_models import GenericFakeChatModel


class ModeloFalso(GenericFakeChatModel):
    """Devuelve en orden las respuestas que le damos. bind_tools no cambia nada.
    Guarda en `recibidos` los mensajes de cada llamada, para ver qué le llegó al modelo."""

    recibidos: list = []

    def bind_tools(self, herramientas, **kwargs):
        return self

    def invoke(self, mensajes, *args, **kwargs):
        self.recibidos.append(mensajes)
        return super().invoke(mensajes, *args, **kwargs)
