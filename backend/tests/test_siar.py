import io
import json
from datetime import date
from urllib.error import HTTPError

import pytest

from app.sources import siar
from scripts.actualizar_siar import rango_a_pedir

LOTE = siar.Lote(("MU21",), date(2030, 1, 1), date(2030, 1, 2))
TOKEN = "token-de-prueba"


def respuesta(codigo_siar="MU21"):
    fila = {
        "Fecha": "2030-01-01T00:00:00",
        "Estacion": codigo_siar,
        "TempMedia": 11.2,
        "TempMax": 18.1,
        "TempMin": 5.9,
        "HumedadMedia": 88.8,
        "Precipitacion": 0.2,
        "EtPMon": None,
    }
    return json.dumps({"datos": [fila], "MensajeRespuesta": None}).encode()


def error_http(codigo, mensaje):
    cuerpo = io.BytesIO(json.dumps({"MensajeRespuesta": mensaje}).encode())
    return HTTPError(f"https://x/?token={TOKEN}", codigo, "Forbidden", {}, cuerpo)


def test_traduce_el_codigo_de_siar_al_nuestro():
    # El MU21 de SiAR es Librilla (nuestro AL52), no nuestro MU21.
    [lectura] = siar.leer_lecturas(respuesta("MU21"))

    assert lectura.estacion == "AL52"
    assert lectura.fecha == date(2030, 1, 1)
    assert lectura.evapotranspiracion is None


def test_rechaza_un_codigo_sin_equivalencia():
    with pytest.raises(ValueError):
        siar.leer_lecturas(respuesta("MU999"))


def test_la_equivalencia_es_uno_a_uno():
    assert len(siar.NUESTRO_CODIGO) == len(siar.EQUIVALENCIAS) == 32


def test_los_lotes_respetan_el_limite_y_no_pierden_nada():
    rango = (date(2030, 1, 1), date(2030, 1, 30))
    lotes = siar.planificar({c: rango for c in siar.EQUIVALENCIAS.values()})

    assert all(l.registros <= siar.MAX_REGISTROS_MINUTO for l in lotes)
    assert sum(l.registros for l in lotes) == 32 * 30


def test_parte_los_rangos_largos():
    lotes = siar.planificar({"MU01": (date(2030, 1, 1), date(2030, 12, 31))})

    assert [l.registros for l in lotes] == [100, 100, 100, 65]


def test_espera_y_reintenta_si_se_llena_el_minuto():
    respuestas = [error_http(403, "rebasaría el máximo en un minuto"), io.BytesIO(respuesta())]
    esperas = []

    def abrir(url, timeout):
        siguiente = respuestas.pop(0)
        if isinstance(siguiente, Exception):
            raise siguiente
        return siguiente

    lecturas = siar.descargar_lote(TOKEN, LOTE, abrir=abrir, esperar=esperas.append)

    assert len(lecturas) == 1
    assert esperas == [siar.ESPERA_SEGUNDOS]


def test_el_error_no_contiene_el_token():
    def abrir(url, timeout):
        raise error_http(403, "no autorizado")

    with pytest.raises(siar.SiarError) as error:
        siar.descargar_lote(TOKEN, LOTE, abrir=abrir)

    assert TOKEN not in str(error.value)
    assert error.value.__suppress_context__


def test_rango_incremental():
    ayer = date(2030, 3, 31)

    assert rango_a_pedir(None, ayer, None) == (date(2030, 3, 25), ayer)
    assert rango_a_pedir(date(2030, 3, 29), ayer, None) == (date(2030, 3, 29), ayer)
    assert rango_a_pedir(date(2030, 3, 29), ayer, 7) == (date(2030, 3, 25), ayer)
