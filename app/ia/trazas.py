import os

from langfuse.langchain import CallbackHandler


def configuracion_de_trazas(chat_id):
    """Manda cada pregunta a Langfuse como una traza, agrupada por chat (su sesión).

    Sin claves no agrega nada: los tests y quien no levante Langfuse no lo necesitan.
    """
    if not os.environ.get("LANGFUSE_PUBLIC_KEY"):
        return {}
    return {"callbacks": [CallbackHandler()], "metadata": {"langfuse_session_id": chat_id}}
