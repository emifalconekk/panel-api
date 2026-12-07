"""Evalúa al agente con Ragas: corre el set de preguntas con Gemini y los datos reales.

Uso: uv run --env-file .env python -m app.ia.evaluar
Deja la tabla en evaluacion/resultados.csv.
"""

import json
import os
import warnings
from datetime import datetime
from pathlib import Path

import psycopg
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from ragas import EvaluationDataset, evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.run_config import RunConfig

from app.clima.cliente import ClimaOpenMeteo
from app.config import url_postgres
from app.ia.agente import crear_agente, crear_modelo
from app.ia.citas import fragmentos_leidos
from app.ia.contexto import ContextoAgente
from app.rag.indexar import crear_embeddings

CARPETA = Path(__file__).resolve().parents[2] / "evaluacion"
# Ragas manda datos de uso a sus servidores si no se le dice que no.
os.environ["RAGAS_DO_NOT_TRACK"] = "true"
COLUMNAS_DE_LA_MUESTRA = ["user_input", "response", "retrieved_contexts", "reference"]


def cargar_preguntas():
    return json.loads((CARPETA / "preguntas.json").read_text(encoding="utf-8"))


def muestra(referencia, mensajes):
    """Lo que Ragas necesita de una respuesta: pregunta, respuesta, lo que leyó y lo esperado."""
    pregunta = next(m for m in reversed(mensajes) if isinstance(m, HumanMessage))
    return {
        "user_input": pregunta.text,
        "response": mensajes[-1].text,
        "retrieved_contexts": [f"{f['titulo']}: {f['texto']}" for f in fragmentos_leidos(mensajes)],
        "reference": referencia,
    }


def _responder(agente, pregunta, contexto, numero):
    # Un hilo por pregunta: ninguna respuesta ve la conversación de otra.
    hilo = {"configurable": {"thread_id": f"evaluacion-{numero}"}}
    return agente.invoke({"messages": [HumanMessage(pregunta)]}, hilo, context=contexto)["messages"]


def juez():
    """Gemini como juez de Ragas.

    bypass_n: Gemini no acepta varios candidatos en una llamada, así que Ragas los pide de a uno.
    """
    return LangchainLLMWrapper(crear_modelo(), bypass_n=True)


def _metricas():
    # Las métricas nuevas de Ragas piden otro cliente de Gemini; estas avisan que son viejas.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        from ragas.metrics import Faithfulness, LLMContextRecall, ResponseRelevancy
    return [Faithfulness(), ResponseRelevancy(), LLMContextRecall()]


def _puntuar(muestras):
    resultado = evaluate(
        dataset=EvaluationDataset.from_list(muestras),
        metrics=_metricas(),
        llm=juez(),
        embeddings=LangchainEmbeddingsWrapper(crear_embeddings()),
        # De a una llamada: el plan gratis de Gemini limita las llamadas por minuto.
        run_config=RunConfig(max_workers=1, timeout=180),
    )
    return resultado.to_pandas()


def evaluar():
    preguntas = cargar_preguntas()
    agente = crear_agente(checkpointer=InMemorySaver())
    with psycopg.connect(url_postgres(), autocommit=True) as conexion:
        contexto = ContextoAgente(conexion, ClimaOpenMeteo(), datetime.now(), crear_embeddings())
        muestras = [
            muestra(p["referencia"], _responder(agente, p["pregunta"], contexto, numero))
            for numero, p in enumerate(preguntas, start=1)
        ]
    tabla = _puntuar(muestras)
    tabla.insert(0, "tipo", [p["tipo"] for p in preguntas])
    tabla.to_csv(CARPETA / "resultados.csv", index=False)
    metricas = [c for c in tabla.columns if c not in COLUMNAS_DE_LA_MUESTRA + ["tipo"]]
    print(tabla[["tipo", "user_input", *metricas]].round(2).to_string())
    print("\nPromedio por tipo:")
    print(tabla.groupby("tipo")[metricas].mean().round(2).to_string())


if __name__ == "__main__":
    evaluar()
