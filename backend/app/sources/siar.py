"""Datos observados de SiAR (Ministerio de Agricultura, Pesca y Alimentación).

SiAR usa sus propios códigos de estación, que además coinciden en parte con los
nuestros para estaciones distintas: nuestro MU21 no es su MU21. Por eso todo lo
que entra se traduce con EQUIVALENCIAS.

El token viaja en la URL, así que la URL nunca se imprime ni aparece en errores.
"""

import json
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from .modelos import LecturaDiaria

URL = "https://servicio.mapa.gob.es/siarapi/API/V1/Datos/Diarios/ESTACION"
ATRIBUCION = "SiAR, Ministerio de Agricultura, Pesca y Alimentación"
MAX_REGISTROS_MINUTO = 100
# Con 60 o más estaciones en la misma dirección el servicio responde con un error 500.
MAX_ESTACIONES_PETICION = 40
ESPERA_SEGUNDOS = 61

# Nuestro código -> código en SiAR. Emparejadas por coordenadas (menos de 500 m)
# y revisadas comparando municipio y paraje.
EQUIVALENCIAS = {
    "AL31": "MU02", "AL41": "MU101", "AL52": "MU21", "CA21": "MU19",
    "CA42": "MU03", "CA91": "MU107", "CI22": "MU110", "CI32": "MU20",
    "CI52": "MU102", "CR32": "MU108", "CR42": "MU14", "CR52": "MU106",
    "JU42": "MU18", "JU52": "MU114", "JU71": "MU112", "JU81": "MU125",
    "LO21": "MU16", "LO31": "MU01", "LO41": "MU08", "LO61": "MU109",
    "ML21": "MU123", "MO12": "MU11", "MO22": "MU103", "MO51": "MU10",
    "MU21": "MU17", "MU52": "MU104", "MU62": "MU121", "TP22": "MU120",
    "TP42": "MU117", "TP52": "MU130", "TP73": "MU119", "TP91": "MU128",
}
NUESTRO_CODIGO = {siar: nuestro for nuestro, siar in EQUIVALENCIAS.items()}
# Fuera de Murcia nuestro código es el de SiAR con este prefijo.
PREFIJO = "S-"


def nuestro_codigo(codigo_siar: str) -> str:
    if codigo_siar in NUESTRO_CODIGO:
        return NUESTRO_CODIGO[codigo_siar]
    # En Murcia solo valen las emparejadas a mano.
    if codigo_siar.startswith("MU"):
        raise ValueError(f"Estación de SiAR sin equivalencia: {codigo_siar}")
    return f"{PREFIJO}{codigo_siar}"


def codigos_a_pedir(nuestros: set[str]) -> dict[str, str]:
    """Código en SiAR -> nuestro código, solo de las estaciones que existen."""
    pedir = {siar: nuestro for nuestro, siar in EQUIVALENCIAS.items() if nuestro in nuestros}
    pedir.update(
        {c.removeprefix(PREFIJO): c for c in sorted(nuestros) if c.startswith(PREFIJO)}
    )
    return pedir


class SiarError(Exception):
    pass


@dataclass(frozen=True)
class Lote:
    codigos_siar: tuple[str, ...]
    desde: date
    hasta: date

    @property
    def registros(self) -> int:
        return len(self.codigos_siar) * ((self.hasta - self.desde).days + 1)


def planificar(rangos: dict[str, tuple[date, date]]) -> list[Lote]:
    """Reparte las peticiones en lotes que no superen el límite de registros.

    `rangos` indica, para cada código de SiAR, las fechas que hay que pedir.
    """
    grupos: dict[tuple[date, date], list[str]] = {}
    for codigo, rango in rangos.items():
        grupos.setdefault(rango, []).append(codigo)

    lotes = []
    for (desde, hasta), codigos in sorted(grupos.items()):
        inicio = desde
        while inicio <= hasta:
            fin = min(hasta, inicio + timedelta(days=MAX_REGISTROS_MINUTO - 1))
            por_lote = min(
                MAX_ESTACIONES_PETICION, MAX_REGISTROS_MINUTO // ((fin - inicio).days + 1)
            )
            for i in range(0, len(codigos), por_lote):
                lotes.append(Lote(tuple(codigos[i : i + por_lote]), inicio, fin))
            inicio = fin + timedelta(days=1)
    return lotes


def construir_url(token: str, lote: Lote) -> str:
    parametros = [("token", token)]
    parametros += [("Id", codigo) for codigo in lote.codigos_siar]
    parametros += [
        ("FechaInicial", lote.desde.isoformat()),
        ("FechaFinal", lote.hasta.isoformat()),
    ]
    # '%' se respeta por si el token ya viene codificado.
    return f"{URL}?{urlencode(parametros, safe='%')}"


def leer_lecturas(contenido: bytes) -> list[LecturaDiaria]:
    lecturas = []
    for fila in json.loads(contenido).get("datos") or []:
        codigo_siar = fila["Estacion"]
        lecturas.append(
            LecturaDiaria(
                estacion=nuestro_codigo(codigo_siar),
                fecha=date.fromisoformat(fila["Fecha"][:10]),
                temp_media=fila.get("TempMedia"),
                temp_max=fila.get("TempMax"),
                temp_min=fila.get("TempMin"),
                humedad_media=fila.get("HumedadMedia"),
                precipitacion=fila.get("Precipitacion"),
                evapotranspiracion=fila.get("EtPMon"),
            )
        )
    return lecturas


def descargar_lote(
    token: str,
    lote: Lote,
    abrir: Callable = urlopen,
    esperar: Callable[[float], None] = time.sleep,
    intentos: int = 3,
) -> list[LecturaDiaria]:
    for intento in range(1, intentos + 1):
        try:
            with abrir(construir_url(token, lote), timeout=60) as respuesta:
                return leer_lecturas(respuesta.read())
        except HTTPError as error:
            detalle = error.read().decode("utf-8", "replace").lower()
            limite = "rebasar" in detalle
            if limite and "minuto" in detalle and intento < intentos:
                esperar(ESPERA_SEGUNDOS)
                continue
            if limite:
                raise SiarError("Se ha alcanzado el límite de descargas de SiAR") from None
            if error.code in (401, 403):
                raise SiarError(
                    "SiAR rechaza el token. Revisa SIAR_TOKEN y el alta en Mi SiAR"
                ) from None
            raise SiarError(f"SiAR respondió con HTTP {error.code}") from None
        except URLError:
            raise SiarError("No se ha podido conectar con SiAR") from None
    raise SiarError("No se ha podido descargar de SiAR")


def descargar(
    token: str,
    lotes: list[Lote],
    abrir: Callable = urlopen,
    esperar: Callable[[float], None] = time.sleep,
) -> Iterator[list[LecturaDiaria]]:
    """Descarga los lotes uno a uno, parando cuando se llena el cupo del minuto."""
    gastados = 0
    for lote in lotes:
        if gastados + lote.registros > MAX_REGISTROS_MINUTO:
            esperar(ESPERA_SEGUNDOS)
            gastados = 0
        yield descargar_lote(token, lote, abrir, esperar)
        gastados += lote.registros
