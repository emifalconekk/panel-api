"""Criterios de la búsqueda híbrida (como GAI-16 del Reto): significado + palabras, con RRF."""

from app.datos.repositorio import reemplazar_fragmentos
from app.rag.buscar import buscar_fragmentos
from app.rag.fragmentar import Fragmento
from tests.falsos import vector


def mezcla(*pesos_por_eje):
    """Vector con varios ejes: cuanto más pesa el eje 1, más se parece a la consulta."""
    valores = vector(0)
    valores[0] = 0.0
    for eje, peso in pesos_por_eje:
        valores[eje] = peso
    return valores


CONSULTA_POR_SIGNIFICADO = vector(1)


def guardar(conexion, *fragmentos_con_vector):
    fragmentos = [fragmento for fragmento, _ in fragmentos_con_vector]
    vectores = [vector_ for _, vector_ in fragmentos_con_vector]
    reemplazar_fragmentos(conexion, "notas.md", fragmentos, vectores)


def titulos(resultados):
    return [resultado["titulo"] for resultado in resultados]


def test_encuentra_por_significado_aunque_no_comparta_palabras(conexion):
    guardar(
        conexion,
        (Fragmento("Hidratación", "Agua con sal después de entrenar."), vector(2)),
        (Fragmento("Calor", "La FC sube con temperatura alta."), vector(1)),
    )

    resultados = buscar_fragmentos(conexion, "bochorno", CONSULTA_POR_SIGNIFICADO)

    assert titulos(resultados)[0] == "Calor"


def test_encuentra_por_palabras_aunque_el_vector_apunte_a_otro_lado(conexion):
    guardar(
        conexion,
        (Fragmento("Calor", "La FC sube con temperatura alta."), vector(1)),
        (Fragmento("Sensor", "En noches frías el sensor óptico falla."), vector(2)),
    )

    resultados = buscar_fragmentos(conexion, "sensor óptico", CONSULTA_POR_SIGNIFICADO)

    assert "Sensor" in titulos(resultados)


def test_rrf_premia_al_que_aparece_en_las_dos_busquedas(conexion):
    guardar(
        conexion,
        # El más parecido por significado, pero no dice "calor".
        (Fragmento("Gimnasio", "Push y pull no interfieren."), mezcla((1, 1.0))),
        # Segundo por significado y primero por palabras: gana con RRF.
        (Fragmento("Calor", "Con calor la FC sube. El calor pesa."), mezcla((1, 1.0), (2, 0.5))),
        (Fragmento("Verano", "En verano el calor resta segundos."), mezcla((1, 1.0), (2, 1.0))),
    )

    resultados = buscar_fragmentos(conexion, "calor", CONSULTA_POR_SIGNIFICADO)

    assert titulos(resultados) == ["Calor", "Verano", "Gimnasio"]


def test_devuelve_como_mucho_la_cantidad_pedida_con_su_texto(conexion):
    guardar(
        conexion,
        *[(Fragmento(f"Nota {n}", f"Texto {n}."), vector(1)) for n in range(5)],
    )

    resultados = buscar_fragmentos(conexion, "texto", CONSULTA_POR_SIGNIFICADO, cantidad=2)

    assert len(resultados) == 2
    assert set(resultados[0]) >= {"documento", "titulo", "texto"}
