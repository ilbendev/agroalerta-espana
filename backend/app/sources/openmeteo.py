"""Previsión diaria de Open-Meteo (CC BY 4.0, gratis para uso no comercial).

La descarga y la lectura van separadas para poder probar la lectura sin internet.
"""

import json
import time
from collections.abc import Callable
from datetime import date
from urllib.parse import urlencode
from urllib.request import urlopen

from .modelos import Estacion, PrevisionDiaria

URL = "https://api.open-meteo.com/v1/forecast"
ATRIBUCION = "Previsión: Open-Meteo.com (CC BY 4.0)"
DIAS = 7
# Todas las coordenadas de España no caben en una sola dirección web.
POR_PETICION = 100

# Nombre en Open-Meteo -> nombre en nuestro modelo
VARIABLES = {
    "temperature_2m_min": "temp_min",
    "temperature_2m_max": "temp_max",
    "precipitation_sum": "precipitacion",
    "et0_fao_evapotranspiration": "evapotranspiracion",
}


def construir_url(estaciones: list[Estacion]) -> str:
    parametros = {
        "latitude": ",".join(str(e.latitud) for e in estaciones),
        "longitude": ",".join(str(e.longitud) for e in estaciones),
        "elevation": ",".join(str(e.altitud) for e in estaciones),
        "daily": ",".join(VARIABLES),
        "timezone": "Europe/Madrid",
        "forecast_days": DIAS,
    }
    return f"{URL}?{urlencode(parametros, safe=',/')}"


def leer_prevision(contenido: bytes, estaciones: list[Estacion]) -> list[PrevisionDiaria]:
    datos = json.loads(contenido)
    # Con una sola ubicación devuelve un objeto; con varias, una lista.
    if isinstance(datos, dict):
        datos = [datos]
    # Los resultados llegan en el mismo orden que las coordenadas enviadas.
    if len(datos) != len(estaciones):
        raise ValueError(f"Se esperaban {len(estaciones)} resultados y hay {len(datos)}")

    previsiones = []
    for estacion, resultado in zip(estaciones, datos):
        diario = resultado["daily"]
        for i, dia in enumerate(diario["time"]):
            valores = {campo: diario[nombre][i] for nombre, campo in VARIABLES.items()}
            previsiones.append(
                PrevisionDiaria(estacion.codigo, date.fromisoformat(dia), **valores)
            )
    return previsiones


def descargar_prevision(
    estaciones: list[Estacion],
    abrir: Callable = urlopen,
    esperar: Callable[[float], None] = time.sleep,
) -> list[PrevisionDiaria]:
    previsiones = []
    for inicio in range(0, len(estaciones), POR_PETICION):
        if inicio:
            esperar(1)  # el servicio es gratuito: sin ráfagas
        tanda = estaciones[inicio : inicio + POR_PETICION]
        with abrir(construir_url(tanda), timeout=60) as respuesta:
            previsiones += leer_prevision(respuesta.read(), tanda)
    return previsiones
