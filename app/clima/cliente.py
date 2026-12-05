import httpx

from app.clima.traduccion import horas_de_pronostico

URL = "https://api.open-meteo.com/v1/forecast"
VARIABLES_POR_HORA = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,"
    "precipitation_probability,wind_speed_10m,uv_index"
)


class ErrorClima(Exception):
    pass


class ClimaOpenMeteo:
    def __init__(self, transporte=None):
        self._http = httpx.Client(transport=transporte, timeout=15)

    def pronostico_por_hora(self, latitud, longitud):
        parametros = {
            "latitude": latitud,
            "longitude": longitud,
            "hourly": VARIABLES_POR_HORA,
            # "auto": Open-Meteo deduce la zona de las coordenadas, así sirve si viajás.
            "timezone": "auto",
            "forecast_days": 2,
        }
        try:
            respuesta = self._http.get(URL, params=parametros)
            if respuesta.status_code != 200:
                raise ErrorClima(f"Open-Meteo respondió {respuesta.status_code}")
            return horas_de_pronostico(respuesta.json())
        except (httpx.HTTPError, ValueError, KeyError) as error:
            raise ErrorClima(f"No se pudo leer el pronóstico: {error}") from error
