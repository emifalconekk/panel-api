from langchain_core.language_models.fake_chat_models import GenericFakeChatModel


class ModeloFalso(GenericFakeChatModel):
    """Devuelve en orden las respuestas que le damos. bind_tools no cambia nada."""

    def bind_tools(self, herramientas, **kwargs):
        return self
