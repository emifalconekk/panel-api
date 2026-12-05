from dataclasses import dataclass


@dataclass(frozen=True)
class HoraClima:
    hora: str
    temperatura: float | None
    sensacion: float | None
    humedad: int | None
    prob_lluvia: int | None
    viento: float | None
    uv: float | None


def horas_de_pronostico(respuesta):
    columnas = respuesta["hourly"]
    return [
        HoraClima(
            hora=hora,
            temperatura=columnas["temperature_2m"][i],
            sensacion=columnas["apparent_temperature"][i],
            humedad=columnas["relative_humidity_2m"][i],
            prob_lluvia=columnas["precipitation_probability"][i],
            viento=columnas["wind_speed_10m"][i],
            uv=columnas["uv_index"][i],
        )
        for i, hora in enumerate(columnas["time"])
    ]
