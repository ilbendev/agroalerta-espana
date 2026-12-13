"""Estaciones del resto de España.

El listado se generó con las estaciones activas de SiAR (red `SiAR`, códigos `S-`).
Donde SiAR no tiene ninguna hay un punto en la capital de provincia (red `PUNTO`,
códigos `P-`), que solo tiene previsión. Murcia viene aparte, de sus datos abiertos.
"""

import csv
from pathlib import Path

from .modelos import Estacion

LISTADO = Path(__file__).resolve().parents[1] / "datos" / "estaciones_espana.csv"


def leer_estaciones(ruta: Path = LISTADO) -> list[Estacion]:
    with ruta.open(encoding="utf-8", newline="") as fichero:
        return [
            Estacion(
                codigo=fila["codigo"],
                red=fila["red"],
                paraje=fila["paraje"],
                municipio=fila["municipio"],
                latitud=float(fila["latitud"]),
                longitud=float(fila["longitud"]),
                altitud=int(fila["altitud"]),
                provincia=fila["provincia"],
            )
            for fila in csv.DictReader(fichero)
        ]
