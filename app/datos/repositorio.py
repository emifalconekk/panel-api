from pathlib import Path

from psycopg import sql
from psycopg.rows import dict_row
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


def leer_metricas(conexion, fecha):
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute("SELECT * FROM metricas_diarias WHERE fecha = %s", (fecha,))
        fila = cursor.fetchone()
    if fila is None:
        return None
    return _sin_crudo(fila)


def leer_actividades(conexion, fecha):
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute("SELECT * FROM actividades WHERE fecha = %s ORDER BY inicio", (fecha,))
        filas = cursor.fetchall()
    return [_sin_crudo(fila) for fila in filas]


def _sin_crudo(fila):
    return {columna: valor for columna, valor in fila.items() if columna != "crudo"}


def km_corridos_por_dia(conexion, desde, hasta):
    filas = conexion.execute(
        "SELECT fecha, SUM(COALESCE(distancia_km, 0)) FROM actividades "
        "WHERE tipo LIKE %s AND fecha BETWEEN %s AND %s GROUP BY fecha",
        ("%running", desde, hasta),
    ).fetchall()
    return {fecha: km for fecha, km in filas}


def reemplazar_fragmentos(conexion, documento, fragmentos, embeddings):
    with conexion.transaction():
        conexion.execute("DELETE FROM fragmentos WHERE documento = %s", (documento,))
        for fragmento, embedding in zip(fragmentos, embeddings, strict=True):
            conexion.execute(
                "INSERT INTO fragmentos (documento, titulo, texto, embedding)"
                " VALUES (%s, %s, %s, %s::vector)",
                (documento, fragmento.titulo, fragmento.texto, str(embedding)),
            )


def guardar_propuesta(conexion, propuesta_id, chat_id, datos):
    conexion.execute(
        "INSERT INTO propuestas (id, chat_id, datos) VALUES (%s, %s, %s)",
        (propuesta_id, chat_id, Jsonb(datos)),
    )


def leer_propuesta(conexion, propuesta_id):
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute("SELECT * FROM propuestas WHERE id = %s", (propuesta_id,))
        return cursor.fetchone()


def propuesta_pendiente(conexion, chat_id):
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            "SELECT * FROM propuestas WHERE chat_id = %s AND estado = 'pendiente'",
            (chat_id,),
        )
        return cursor.fetchone()


def marcar_propuesta(conexion, propuesta_id, estado):
    conexion.execute("UPDATE propuestas SET estado = %s WHERE id = %s", (estado, propuesta_id))
