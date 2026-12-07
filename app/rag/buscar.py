from psycopg.rows import dict_row

SQL = """
WITH por_significado AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> %(vector)s::vector) AS puesto
  FROM fragmentos
  ORDER BY embedding <=> %(vector)s::vector
  LIMIT 20
),
por_palabras AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank(busqueda, q) DESC) AS puesto
  FROM fragmentos, plainto_tsquery('spanish', %(consulta)s) AS q
  WHERE busqueda @@ q
  ORDER BY ts_rank(busqueda, q) DESC
  LIMIT 20
)

SELECT f.documento, f.titulo, f.texto,
       COALESCE(1.0 / (60 + s.puesto), 0) + COALESCE(1.0 / (60 + p.puesto), 0) AS puntaje
FROM por_significado s
FULL OUTER JOIN por_palabras p ON p.id = s.id
JOIN fragmentos f ON f.id = COALESCE(s.id, p.id)
ORDER BY puntaje DESC
LIMIT %(cantidad)s
"""


def buscar_fragmentos(conexion, consulta, vector, cantidad=3):
    with conexion.cursor(row_factory=dict_row) as cursor:
        cursor.execute(SQL, {"vector": str(vector), "consulta": consulta, "cantidad": cantidad})
        return cursor.fetchall()
