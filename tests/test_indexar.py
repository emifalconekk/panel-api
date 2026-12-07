from app.rag.indexar import DIMENSIONES, crear_embeddings, indexar
from tests.falsos import EmbeddingsFalsos


def escribir(carpeta, nombre, texto):
    (carpeta / nombre).write_text(texto, encoding="utf-8")


def fragmentos_guardados(conexion):
    filas = conexion.execute(
        "SELECT documento, titulo, vector_dims(embedding) FROM fragmentos ORDER BY id"
    ).fetchall()
    return filas


def test_guarda_cada_seccion_con_su_embedding(conexion, tmp_path):
    escribir(tmp_path, "notas.md", "## Calor\nLa FC sube.\n\n## Sueño\nDormir 7 h.")

    indexar(conexion, tmp_path, EmbeddingsFalsos())

    assert fragmentos_guardados(conexion) == [
        ("notas.md", "Calor", DIMENSIONES),
        ("notas.md", "Sueño", DIMENSIONES),
    ]


def test_reindexar_reemplaza_y_no_duplica(conexion, tmp_path):
    embeddings = EmbeddingsFalsos()
    escribir(tmp_path, "notas.md", "## Calor\nLa FC sube.\n\n## Sueño\nDormir 7 h.")
    indexar(conexion, tmp_path, embeddings)

    escribir(tmp_path, "notas.md", "## Calor\nLa FC sube mucho.")
    indexar(conexion, tmp_path, embeddings)

    assert fragmentos_guardados(conexion) == [("notas.md", "Calor", DIMENSIONES)]


def test_la_busqueda_por_palabras_entiende_espanol(conexion, tmp_path):
    escribir(tmp_path, "notas.md", "## Calor\nCorriendo con calor la FC sube.")
    indexar(conexion, tmp_path, EmbeddingsFalsos())

    # "correr" y "Corriendo" tienen la misma raíz en el diccionario español.
    encontrados = conexion.execute(
        "SELECT titulo FROM fragmentos WHERE busqueda @@ plainto_tsquery('spanish', 'correr')"
    ).fetchall()

    assert encontrados == [("Calor",)]


def test_los_embeddings_reales_son_de_gemini_y_de_768(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")

    embeddings = crear_embeddings()

    assert embeddings.model.endswith("gemini-embedding-2-preview")
    assert embeddings.output_dimensionality == DIMENSIONES
