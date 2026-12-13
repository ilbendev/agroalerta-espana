"""Forma de las respuestas de la API."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, computed_field

from .riesgos import TipoRiesgo
from .sources import siar

CREDITOS = {
    "carm": "IMIDA, datos abiertos de la Región de Murcia",
    "siar": siar.ATRIBUCION,
}


class EstacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo: str
    red: str
    paraje: str
    municipio: str
    provincia: str
    latitud: float
    longitud: float
    altitud: int


class LecturaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fecha: date
    fuente: str
    temp_media: float | None
    temp_max: float | None
    temp_min: float | None
    humedad_media: float | None
    precipitacion: float | None
    evapotranspiracion: float | None

    @computed_field
    @property
    def credito(self) -> str:
        return CREDITOS[self.fuente]


class DiaPrevisto(BaseModel):
    fecha: date
    temp_min: float | None
    temp_max: float | None
    precipitacion: float | None
    evapotranspiracion: float | None
    riesgo_helada: bool
    riesgo_calor: bool


class PrevisionOut(BaseModel):
    estacion: str
    fuente: str
    actualizada_en: datetime | None
    dias: list[DiaPrevisto]


class DiaEnRiesgo(BaseModel):
    fecha: date
    temperatura: float


class EstacionEnRiesgo(BaseModel):
    codigo: str
    paraje: str
    municipio: str
    provincia: str
    dias: list[DiaEnRiesgo]


class RiesgosOut(BaseModel):
    tipo: TipoRiesgo
    umbral: float
    desde: date
    hasta: date
    fuente: str
    actualizada_en: datetime | None
    estaciones: list[EstacionEnRiesgo]
