"""Tablas de la base de datos."""

from datetime import date, datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, UniqueConstraint, func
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
    provincia: Mapped[str] = mapped_column(String(50), server_default="Murcia", index=True)


class LecturaDB(Base):
    __tablename__ = "lecturas_diarias"
    # Una estación solo puede tener una lectura por día.
    __table_args__ = (
        UniqueConstraint("estacion_codigo", "fecha", name="uq_lectura_estacion_fecha"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    estacion_codigo: Mapped[str] = mapped_column(ForeignKey("estaciones.codigo"))
    fecha: Mapped[date]
    fuente: Mapped[str] = mapped_column(String(10), server_default="carm")
    temp_media: Mapped[float | None]
    temp_max: Mapped[float | None]
    temp_min: Mapped[float | None]
    humedad_media: Mapped[float | None]
    precipitacion: Mapped[float | None]
    evapotranspiracion: Mapped[float | None]


class PrevisionDB(Base):
    """Datos previstos. Van aparte de las lecturas, que son observadas."""

    __tablename__ = "previsiones"
    __table_args__ = (
        UniqueConstraint("estacion_codigo", "fecha", name="uq_prevision_estacion_fecha"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    estacion_codigo: Mapped[str] = mapped_column(ForeignKey("estaciones.codigo"))
    fecha: Mapped[date]
    temp_min: Mapped[float | None]
    temp_max: Mapped[float | None]
    precipitacion: Mapped[float | None]
    evapotranspiracion: Mapped[float | None]
    actualizada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UsuarioDB(Base):
    __tablename__ = "usuarios"
    __table_args__ = (UniqueConstraint("telegram_codigo", name="uq_usuario_telegram_codigo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    hash: Mapped[str] = mapped_column(String(255))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Vacío significa usar el umbral por defecto.
    umbral_helada: Mapped[float | None]
    umbral_calor: Mapped[float | None]
    # Los identificadores de Telegram no caben en 32 bits.
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger)
    telegram_codigo: Mapped[str | None] = mapped_column(String(64))
    telegram_codigo_caduca: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def telegram_vinculado(self) -> bool:
        return self.telegram_chat_id is not None


class FavoritaDB(Base):
    __tablename__ = "favoritas"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True
    )
    estacion_codigo: Mapped[str] = mapped_column(
        ForeignKey("estaciones.codigo"), primary_key=True
    )


class AlertaEnviadaDB(Base):
    """Evita avisar dos veces del mismo riesgo."""

    __tablename__ = "alertas_enviadas"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True
    )
    estacion_codigo: Mapped[str] = mapped_column(
        ForeignKey("estaciones.codigo"), primary_key=True
    )
    fecha: Mapped[date] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10), primary_key=True)
    enviada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class IntentoAccesoDB(Base):
    """Intentos de inicio de sesión dentro de la ventana actual."""

    __tablename__ = "intentos_acceso"

    clave: Mapped[str] = mapped_column(String(64), primary_key=True)
    intentos: Mapped[int]
    desde: Mapped[datetime] = mapped_column(DateTime(timezone=True))
