import json
from datetime import date

import pytest

from app.sources import openmeteo
from app.sources.modelos import Estacion

ESTACIONES = [
    Estacion("ZZ01", "SIAM", "Uno", "Murcia", 37.9, -1.1, 40),
    Estacion("ZZ02", "SIAM", "Dos", "Lorca", 37.6, -1.7, 330),
]


def resultado(minima):
    return {
        "daily": {
            "time": ["2030-01-10"],
            "temperature_2m_min": [minima],
            "temperature_2m_max": [15.0],
            "precipitation_sum": [0.0],
            "et0_fao_evapotranspiration": [None],
        }
    }


def test_asigna_cada_resultado_a_su_estacion_por_orden():
    contenido = json.dumps([resultado(1.5), resultado(-2.0)]).encode()

    primera, segunda = openmeteo.leer_prevision(contenido, ESTACIONES)

    assert (primera.estacion, primera.temp_min) == ("ZZ01", 1.5)
    assert (segunda.estacion, segunda.temp_min) == ("ZZ02", -2.0)
    assert primera.fecha == date(2030, 1, 10)
    assert primera.evapotranspiracion is None


def test_acepta_el_formato_de_una_sola_ubicacion():
    contenido = json.dumps(resultado(3.0)).encode()

    [prevision] = openmeteo.leer_prevision(contenido, ESTACIONES[:1])

    assert prevision.temp_min == 3.0


def test_falla_si_faltan_resultados():
    with pytest.raises(ValueError):
        openmeteo.leer_prevision(json.dumps([resultado(1.0)]).encode(), ESTACIONES)


def test_la_url_pide_todas_las_estaciones_a_la_vez():
    url = openmeteo.construir_url(ESTACIONES)

    assert "latitude=37.9,37.6" in url
    assert "elevation=40,330" in url
