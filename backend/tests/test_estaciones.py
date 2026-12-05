from datetime import date

import pytest

from app.carga import guardar_estaciones, guardar_lecturas
from app.sources.modelos import Estacion, LecturaDiaria

ESTACION = Estacion("ZZ01", "SIAM", "Paraje de prueba", "Murcia", 37.9, -1.1, 40)


def lectura(dia: int, estacion: str = "ZZ01") -> LecturaDiaria:
    return LecturaDiaria(estacion, date(2020, 1, dia), 8.0, 15.0, -1.0, 70.0, 0.0, 1.2)


@pytest.fixture
def datos(db):
    guardar_estaciones(db, [ESTACION])
    guardar_lecturas(db, [lectura(1), lectura(2), lectura(3)])


def test_la_carga_no_duplica_y_descarta_estaciones_desconocidas(db, datos):
    resultado = guardar_lecturas(db, [lectura(3), lectura(4), lectura(5, "XX99")])

    assert resultado.insertadas == 1
    assert resultado.sin_estacion == 1


def test_ver_estacion_sin_distinguir_mayusculas(cliente, datos):
    respuesta = cliente.get("/estaciones/zz01")

    assert respuesta.status_code == 200
    assert respuesta.json()["municipio"] == "Murcia"


def test_filtra_lecturas_por_fecha(cliente, datos):
    respuesta = cliente.get("/estaciones/ZZ01/lecturas?desde=2020-01-02&hasta=2020-01-03")

    assert [l["fecha"] for l in respuesta.json()] == ["2020-01-02", "2020-01-03"]


def test_estacion_inexistente(cliente):
    assert cliente.get("/estaciones/NOPE/lecturas").status_code == 404


def test_rango_de_fechas_invertido(cliente, datos):
    respuesta = cliente.get("/estaciones/ZZ01/lecturas?desde=2020-01-03&hasta=2020-01-01")

    assert respuesta.status_code == 422


def test_limite_maximo(cliente, datos):
    assert cliente.get("/estaciones/ZZ01/lecturas?limite=5000").status_code == 422


def test_sin_desde_devuelve_las_mas_recientes_en_orden(cliente, datos):
    respuesta = cliente.get("/estaciones/ZZ01/lecturas?limite=2")

    assert [l["fecha"] for l in respuesta.json()] == ["2020-01-02", "2020-01-03"]
