from app.rag.fragmentar import Fragmento, fragmentar

DOCUMENTO = """# Notas

Introducción que no está en ninguna sección.

## Calor
El calor infla la FC.
Bajar la velocidad en las suaves.

## Sueño
Una noche corta no suspende la sesión.
"""


def test_corta_un_fragmento_por_seccion():
    assert fragmentar(DOCUMENTO) == [
        Fragmento("Calor", "El calor infla la FC.\nBajar la velocidad en las suaves."),
        Fragmento("Sueño", "Una noche corta no suspende la sesión."),
    ]


def test_sin_secciones_no_hay_fragmentos():
    assert fragmentar("# Solo título\n\nTexto suelto.") == []


def test_descarta_secciones_vacias():
    assert fragmentar("## Vacía\n\n## Llena\nAlgo.") == [Fragmento("Llena", "Algo.")]
