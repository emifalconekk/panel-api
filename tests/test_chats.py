from datetime import date

import pytest

from app.chat.chats import ChatInexistente, fecha_del_chat, listar_chats, modo_del_chat

LUNES = date(2026, 12, 7)
JUEVES = date(2026, 12, 10)


def test_un_chat_por_sesion_de_running_de_la_semana_y_uno_general():
    chats = listar_chats(LUNES)

    assert [chat["id"] for chat in chats] == [
        "general",
        "2026-12-09",
        "2026-12-10",
        "2026-12-12",
        "2026-12-13",
    ]


def test_cada_chat_de_sesion_trae_titulo_dia_y_detalle():
    miercoles = listar_chats(LUNES)[1]

    assert miercoles == {
        "id": "2026-12-09",
        "titulo": "Series 6×800 m",
        "subtitulo": "Miércoles 09/12 · @ 3:50/km · rec 2' trote · ~9 km",
        "fecha": "2026-12-09",
    }


def test_la_semana_es_la_de_hoy_aunque_sea_jueves():
    assert listar_chats(JUEVES)[1]["id"] == "2026-12-09"


@pytest.mark.parametrize(
    ("chat_id", "modo"),
    [
        ("general", "general"),
        ("2026-12-09", "consulta"),  # ya pasó
        ("2026-12-10", "ajuste"),  # es hoy
        ("2026-12-12", "ajuste"),  # todavía no llegó
    ],
)
def test_el_modo_sale_de_la_fecha(chat_id, modo):
    assert modo_del_chat(chat_id, JUEVES) == modo


def test_la_fecha_del_chat_general_es_none():
    assert fecha_del_chat("general") is None
    assert fecha_del_chat("2026-12-09") == date(2026, 12, 9)


def test_un_id_que_no_es_chat_es_inexistente():
    with pytest.raises(ChatInexistente):
        fecha_del_chat("cualquier-cosa")
