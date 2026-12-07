"""Imprime el grafo del agente en Mermaid, para verlo en https://mermaid.live.

Uso: uv run python -m app.ia.ver_grafo
"""

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.ia.grafo import construir_grafo
from app.ia.herramientas import actividad, datos_de_hoy


class _ModeloParaDibujar(GenericFakeChatModel):
    # Dibujar no llama al modelo: alcanza con uno falso, sin clave ni red.
    def bind_tools(self, herramientas, **_opciones):
        return self


if __name__ == "__main__":
    modelo = _ModeloParaDibujar(messages=iter([]))
    grafo = construir_grafo(modelo, [datos_de_hoy, actividad])
    print(grafo.get_graph().draw_mermaid())
