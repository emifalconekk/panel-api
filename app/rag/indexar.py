"""Carga los documentos en la tabla fragmentos, con su embedding.

Uso (con las variables del proyecto cargadas): uv run python -m app.rag.indexar
"""

from pathlib import Path

import psycopg
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import url_postgres
from app.datos.repositorio import crear_tablas, reemplazar_fragmentos
from app.rag.fragmentar import fragmentar

# Igual que vector(768) en esquema.sql. El índice HNSW de pgvector no acepta más de 2000.
DIMENSIONES = 768
DOCUMENTOS = Path(__file__).resolve().parents[2] / "documentos"


def crear_embeddings():
    # La clave no se pasa: la librería la lee sola de la variable GOOGLE_API_KEY.
    return GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-2-preview", output_dimensionality=DIMENSIONES
    )


def indexar(conexion, carpeta, embeddings):
    for archivo in sorted(Path(carpeta).glob("*.md")):
        fragmentos = fragmentar(archivo.read_text(encoding="utf-8"))
        textos = [f"{fragmento.titulo}\n{fragmento.texto}" for fragmento in fragmentos]
        reemplazar_fragmentos(
            conexion, archivo.name, fragmentos, embeddings.embed_documents(textos)
        )


if __name__ == "__main__":
    with psycopg.connect(url_postgres(), autocommit=True) as conexion:
        crear_tablas(conexion)
        indexar(conexion, DOCUMENTOS, crear_embeddings())
        total = conexion.execute("SELECT count(*) FROM fragmentos").fetchone()[0]
    print(f"{total} fragmentos indexados desde {DOCUMENTOS}")
