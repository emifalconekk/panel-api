from app.config import zona_por_defecto


def test_la_zona_por_defecto_sale_de_las_variables_de_entorno(monkeypatch):
    monkeypatch.setenv("CLIMA_LATITUD", "-31.4")
    monkeypatch.setenv("CLIMA_LONGITUD", "-58.0")

    assert zona_por_defecto() == (-31.4, -58.0)


def test_sin_variables_la_zona_por_defecto_es_montevideo(monkeypatch):
    monkeypatch.delenv("CLIMA_LATITUD", raising=False)
    monkeypatch.delenv("CLIMA_LONGITUD", raising=False)

    assert zona_por_defecto() == (-34.90, -56.19)
