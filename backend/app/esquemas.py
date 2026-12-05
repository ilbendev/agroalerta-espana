"""Forma de las respuestas de la API."""

from datetime import date

from pydantic import BaseModel, ConfigDict


class EstacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo: str
    red: str
    paraje: str
    municipio: str
    latitud: float
    longitud: float
    altitud: int


class LecturaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fecha: date
    temp_media: float | None
    temp_max: float | None
    temp_min: float | None
    humedad_media: float | None
    precipitacion: float | None
    evapotranspiracion: float | None
