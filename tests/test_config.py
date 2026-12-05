from app.config import url_postgres


def test_database_url_tiene_prioridad(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@h:1/d")
    monkeypatch.setenv("POSTGRES_USER", "otro")

    assert url_postgres() == "postgresql://u:p@h:1/d"


def test_sin_database_url_se_arma_con_las_variables_de_postgres(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_USER", "panel")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secreto")
    monkeypatch.setenv("POSTGRES_DB", "panel")

    assert url_postgres() == "postgresql://panel:secreto@127.0.0.1:5433/panel"


def test_los_caracteres_especiales_de_la_clave_se_escapan_en_la_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_USER", "panel")
    monkeypatch.setenv("POSTGRES_PASSWORD", "ab@c/d#e")
    monkeypatch.setenv("POSTGRES_DB", "panel")

    assert url_postgres() == "postgresql://panel:ab%40c%2Fd%23e@127.0.0.1:5433/panel"
