from datetime import datetime

from app.horario import MADRID, pendientes


def a_las(hora: int, minuto: int = 0, dia: int = 5) -> datetime:
    return datetime(2030, 1, dia, hora, minuto, tzinfo=MADRID)


def test_una_tarea_sale_al_cruzar_su_hora():
    assert pendientes(a_las(6, 59), a_las(7, 0)) == ["prevision"]
    assert pendientes(a_las(7, 0), a_las(7, 1)) == []
    assert pendientes(a_las(9, 29), a_las(9, 30)) == ["siar"]


def test_tras_dormir_dias_cada_tarea_sale_una_vez():
    assert pendientes(a_las(8, dia=1), a_las(8, dia=4)) == ["prevision", "siar"]
