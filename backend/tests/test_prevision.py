from datetime import date

import pytest

from app.carga import guardar_estaciones, guardar_previsiones
from app.main import app
from app.rutas_prevision import hoy
from app.sources.modelos import Estacion, PrevisionDiaria

HOY = date(2030, 1, 10)


def prevision(dia: int, temp_min: float, temp_max: float = 15.0) -> PrevisionDiaria:
    return PrevisionDiaria("ZZ01", date(2030, 1, dia), temp_min, temp_max, 0.0, 1.0)


@pytest.fixture
def datos(db, cliente):
    # "Hoy" se fija para que los tests no dependan del calendario real.
    app.dependency_overrides[hoy] = lambda: HOY
    guardar_estaciones(db, [Estacion("ZZ01", "SIAM", "Prueba", "Murcia", 37.9, -1.1, 40)])
    guardar_previsiones(db, [prevision(9, -5.0), prevision(10, 8.0), prevision(11, 1.0)])


def test_solo_devuelve_dias_desde_hoy_y_marca_el_riesgo(cliente, datos):
    cuerpo = cliente.get("/estaciones/ZZ01/prevision").json()

    assert [d["fecha"] for d in cuerpo["dias"]] == ["2030-01-10", "2030-01-11"]
    assert [d["riesgo_helada"] for d in cuerpo["dias"]] == [False, True]
    assert "Open-Meteo" in cuerpo["fuente"]


def test_una_prevision_nueva_sustituye_a_la_anterior(db, cliente, datos):
    guardar_previsiones(db, [prevision(11, 9.0)])

    dias = cliente.get("/estaciones/ZZ01/prevision").json()["dias"]

    assert len(dias) == 2
    assert dias[1]["temp_min"] == 9.0


def test_riesgos_de_helada(cliente, datos):
    cuerpo = cliente.get("/riesgos?tipo=helada").json()

    [estacion] = cuerpo["estaciones"]
    assert estacion["dias"] == [{"fecha": "2030-01-11", "temperatura": 1.0}]


def test_riesgos_respeta_el_numero_de_dias(cliente, datos):
    assert cliente.get("/riesgos?tipo=helada&dias=1").json()["estaciones"] == []


def test_riesgos_con_umbral_propio(cliente, datos):
    cuerpo = cliente.get("/riesgos?tipo=calor&umbral=15").json()

    assert len(cuerpo["estaciones"][0]["dias"]) == 2


def test_tipo_de_riesgo_no_valido(cliente, datos):
    assert cliente.get("/riesgos?tipo=nieve").status_code == 422
