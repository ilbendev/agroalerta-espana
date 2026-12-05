"""Tablas de la base de datos."""

from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class EstacionDB(Base):
    __tablename__ = "estaciones"

    codigo: Mapped[str] = mapped_column(String(10), primary_key=True)
    red: Mapped[str] = mapped_column(String(10))
    paraje: Mapped[str] = mapped_column(String(100))
    municipio: Mapped[str] = mapped_column(String(100))
    latitud: Mapped[float]
    longitud: Mapped[float]
    altitud: Mapped[int]


class LecturaDB(Base):
    __tablename__ = "lecturas_diarias"
    # Una estación solo puede tener una lectura por día.
    __table_args__ = (
        UniqueConstraint("estacion_codigo", "fecha", name="uq_lectura_estacion_fecha"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    estacion_codigo: Mapped[str] = mapped_column(ForeignKey("estaciones.codigo"))
    fecha: Mapped[date]
    temp_media: Mapped[float | None]
    temp_max: Mapped[float | None]
    temp_min: Mapped[float | None]
    humedad_media: Mapped[float | None]
    precipitacion: Mapped[float | None]
    evapotranspiracion: Mapped[float | None]
