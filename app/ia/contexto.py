from dataclasses import dataclass
from datetime import datetime

import psycopg

from app.clima.cliente import ClimaOpenMeteo


@dataclass
class ContextoAgente:
    """Lo que las herramientas necesitan y el modelo nunca ve ni puede elegir."""

    conexion: psycopg.Connection
    clima: ClimaOpenMeteo
    ahora: datetime
