"""Lectura de los CSV de datos abiertos de la Región de Murcia (red del IMIDA).

Los ficheros diarios de 2018 a 2020 usan ';' como separador y coma decimal.
La lista de estaciones usa ',' como separador y punto decimal.
"""

import csv
import io
from datetime import date, datetime

from .modelos import Estacion, LecturaDiaria

URL_BASE = "https://datosabiertos.carm.es/odata/Agricultura"
URL_ESTACIONES = f"{URL_BASE}/IMIDA_estaciones.csv"
ANIOS_HISTORICO = (2018, 2019, 2020)


def url_lecturas(anio: int) -> str:
    return f"{URL_BASE}/IMIDA_dia_{anio}.csv"


def _decodificar(contenido: bytes) -> str:
    # Unos años vienen en UTF-8/ASCII y otros en Latin-1.
    try:
        return contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenido.decode("latin-1")


def _filas(contenido: bytes, separador: str, columnas: set[str]) -> csv.DictReader:
    lector = csv.DictReader(io.StringIO(_decodificar(contenido)), delimiter=separador)
    faltan = columnas - set(lector.fieldnames or [])
    if faltan:
        raise ValueError(f"Formato inesperado, faltan columnas: {sorted(faltan)}")
    return lector


def _decimal(texto: str | None) -> float | None:
    texto = (texto or "").strip()
    if not texto:
        return None
    return float(texto.replace(",", "."))


def _fecha(texto: str) -> date:
    # El año viene con dos cifras: 01/01/18 es 2018.
    return datetime.strptime(texto.strip(), "%d/%m/%y").date()


def leer_estaciones(contenido: bytes) -> list[Estacion]:
    columnas = {"CODEST", "RED", "PARAJE", "MUNICIPIO", "LATITUD", "LONGITUD", "ALTITUD"}
    return [
        Estacion(
            codigo=fila["CODEST"],
            red=fila["RED"],
            paraje=fila["PARAJE"],
            municipio=fila["MUNICIPIO"],
            latitud=float(fila["LATITUD"]),
            longitud=float(fila["LONGITUD"]),
            altitud=int(fila["ALTITUD"]),
        )
        for fila in _filas(contenido, ",", columnas)
    ]


def leer_lecturas(contenido: bytes) -> list[LecturaDiaria]:
    columnas = {"FECHA", "EST", "TMED", "TMAX", "TMIN", "HRMED", "PREC", "ETO"}
    return [
        LecturaDiaria(
            estacion=fila["EST"],
            fecha=_fecha(fila["FECHA"]),
            temp_media=_decimal(fila["TMED"]),
            temp_max=_decimal(fila["TMAX"]),
            temp_min=_decimal(fila["TMIN"]),
            humedad_media=_decimal(fila["HRMED"]),
            precipitacion=_decimal(fila["PREC"]),
            evapotranspiracion=_decimal(fila["ETO"]),
        )
        for fila in _filas(contenido, ";", columnas)
    ]
