from pathlib import Path

from psycopg import sql
from psycopg.types.json import Jsonb

ESQUEMA = Path(__file__).with_name("esquema.sql")


def crear_tablas(conexion):
    conexion.execute(ESQUEMA.read_text(encoding="utf-8"))


def guardar_metricas(conexion, fila):
    _guardar(conexion, "metricas_diarias", "fecha", fila)


def guardar_actividad(conexion, fila):
    _guardar(conexion, "actividades", "id", fila)


def _guardar(conexion, tabla, clave, fila):
    columnas = list(fila)
    actualizables = [columna for columna in columnas if columna != clave]
    consulta = sql.SQL(
        "INSERT INTO {tabla} ({columnas}) VALUES ({valores}) "
        "ON CONFLICT ({clave}) DO UPDATE SET {cambios}, sincronizado_en = now()"
    ).format(
        tabla=sql.Identifier(tabla),
        columnas=sql.SQL(", ").join(map(sql.Identifier, columnas)),
        valores=sql.SQL(", ").join(sql.Placeholder() * len(columnas)),
        clave=sql.Identifier(clave),
        cambios=sql.SQL(", ").join(
            sql.SQL("{0} = EXCLUDED.{0}").format(sql.Identifier(columna))
            for columna in actualizables
        ),
    )
    valores = [Jsonb(fila[c]) if c == "crudo" else fila[c] for c in columnas]
    conexion.execute(consulta, valores)
