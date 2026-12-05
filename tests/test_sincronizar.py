import json
from datetime import date
from pathlib import Path

from app.garmin.cliente import ErrorGarmin
from app.sincronizar import dias_a_sincronizar, sincronizar

FIXTURES = Path(__file__).parent / "fixtures" / "garmin"
HOY = date(2026, 12, 5)


def fixture(nombre):
    return json.loads((FIXTURES / f"{nombre}.json").read_text(encoding="utf-8"))


class ClienteFalso:
    def __init__(self, fallan=()):
        self.llamadas = []
        self._fallan = fallan

    def llamar(self, herramienta, argumentos):
        self.llamadas.append((herramienta, argumentos))
        if argumentos.get("date") in self._fallan:
            raise ErrorGarmin("Garmin caído")
        return {
            "get_sleep_data": fixture("sueno"),
            "get_hrv_data": fixture("hrv"),
            "get_daily_summary": fixture("resumen_diario"),
            "get_training_readiness": fixture("readiness_vacio"),
            "get_activities_by_date": fixture("actividades"),
        }[herramienta]


class RepositorioFalso:
    def __init__(self):
        self.metricas = []
        self.actividades = []

    def guardar_metricas(self, fila):
        self.metricas.append(fila)

    def guardar_actividad(self, fila):
        self.actividades.append(fila)


def test_los_dias_a_sincronizar_terminan_hoy_y_van_del_mas_viejo_al_mas_nuevo():
    dias = dias_a_sincronizar(HOY, 3)

    assert dias == [date(2026, 12, 3), date(2026, 12, 4), date(2026, 12, 5)]


def test_sincroniza_un_dia_de_metricas_por_cada_fecha_pedida():
    cliente, repositorio = ClienteFalso(), RepositorioFalso()

    resultado = sincronizar(cliente, repositorio, HOY, dias=3)

    assert [fila["fecha"] for fila in repositorio.metricas] == dias_a_sincronizar(HOY, 3)
    assert resultado.dias_guardados == 3


def test_pide_las_actividades_de_todo_el_rango_en_una_sola_llamada():
    cliente, repositorio = ClienteFalso(), RepositorioFalso()

    resultado = sincronizar(cliente, repositorio, HOY, dias=3)

    pedidas = [a for h, a in cliente.llamadas if h == "get_activities_by_date"]
    assert pedidas == [{"startDate": "2026-12-03", "endDate": "2026-12-05"}]
    assert len(repositorio.actividades) == 5
    assert resultado.actividades_guardadas == 5


def test_un_dia_que_falla_no_frena_los_demas_y_queda_en_el_resultado():
    cliente, repositorio = ClienteFalso(fallan={"2026-12-04"}), RepositorioFalso()

    resultado = sincronizar(cliente, repositorio, HOY, dias=3)

    assert [fila["fecha"] for fila in repositorio.metricas] == [date(2026, 12, 3), HOY]
    assert resultado.dias_con_error == [date(2026, 12, 4)]
