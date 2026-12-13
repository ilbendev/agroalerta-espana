"""Estructuras comunes que devuelven las fuentes de datos."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Estacion:
    codigo: str
    red: str
    paraje: str
    municipio: str
    latitud: float
    longitud: float
    altitud: int
    provincia: str = "Murcia"


@dataclass(frozen=True)
class LecturaDiaria:
    estacion: str
    fecha: date
    temp_media: float | None
    temp_max: float | None
    temp_min: float | None
    humedad_media: float | None
    precipitacion: float | None
    evapotranspiracion: float | None


@dataclass(frozen=True)
class PrevisionDiaria:
    estacion: str
    fecha: date
    temp_min: float | None
    temp_max: float | None
    precipitacion: float | None
    evapotranspiracion: float | None
