from dataclasses import dataclass
from datetime import datetime

import psycopg
from langchain_core.embeddings import Embeddings

from app.clima.cliente import ClimaOpenMeteo


@dataclass
class ContextoAgente:
    """Lo que las herramientas necesitan y el modelo nunca ve ni puede elegir."""

    conexion: psycopg.Connection
    clima: ClimaOpenMeteo
    ahora: datetime
    # Para buscar_en_notas. Por defecto None: las otras herramientas no lo usan.
    embeddings: Embeddings | None = None
