import os
from urllib.parse import quote


def url_postgres():
    if "DATABASE_URL" in os.environ:
        return os.environ["DATABASE_URL"]
    usuario = quote(os.environ["POSTGRES_USER"], safe="")
    clave = quote(os.environ["POSTGRES_PASSWORD"], safe="")
    base = os.environ["POSTGRES_DB"]
    # 127.0.0.1 y no localhost: en Windows localhost prueba primero IPv6 y espera un timeout.
    # 5433: el 5432 del host lo usa otro Postgres (ver notas/decisiones.md).
    return f"postgresql://{usuario}:{clave}@127.0.0.1:5433/{base}"


def zona_por_defecto():
    # Para consultas sin ubicación (sin permiso del navegador). Por defecto, Montevideo.
    latitud = float(os.environ.get("CLIMA_LATITUD", "-34.90"))
    longitud = float(os.environ.get("CLIMA_LONGITUD", "-56.19"))
    return latitud, longitud
