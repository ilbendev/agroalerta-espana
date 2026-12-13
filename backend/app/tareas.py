"""Descargas que se lanzan a mano (scripts) o desde el planificador.

Los errores salen como excepciones normales para que quien llame decida qué hacer.
"""

from collections.abc import Callable
from datetime import date, timedelta

from sqlalchemy import func, select

from .carga import guardar_lecturas_siar, guardar_previsiones
from .config import settings
from .db import SessionLocal
from .fechas import hoy
from .orm import EstacionDB, LecturaDB
from .sources import openmeteo, siar
from .sources.modelos import Estacion

# Con unas 500 estaciones, una semana ya son 3.500 registros (100 por minuto).
DIAS_INICIALES = 7
MAX_DIAS = 280
# Límite diario de SiAR.
MAX_REGISTROS_DIA = 10_000


class TareaError(Exception):
    pass


def actualizar_previsiones() -> tuple[int, int]:
    """Devuelve cuántas previsiones se han guardado y de cuántas estaciones."""
    # Una sola transacción: si algo falla, se conserva la previsión anterior.
    with SessionLocal() as session, session.begin():
        estaciones = [
            Estacion(
                e.codigo,
                e.red,
                e.paraje,
                e.municipio,
                e.latitud,
                e.longitud,
                e.altitud,
                e.provincia,
            )
            for e in session.scalars(select(EstacionDB).order_by(EstacionDB.codigo))
        ]
        if not estaciones:
            raise TareaError("No hay estaciones. Carga antes el histórico.")
        total = guardar_previsiones(session, openmeteo.descargar_prevision(estaciones))
    return total, len(estaciones)


def rango_a_pedir(ultima: date | None, ayer: date, dias: int | None) -> tuple[date, date]:
    inicio = ayer - timedelta(days=(dias or DIAS_INICIALES) - 1)
    # Se repite el último día guardado porque SiAR puede corregirlo al validarlo.
    if dias is None and ultima is not None:
        inicio = max(inicio, min(ultima, ayer))
    return inicio, ayer


def actualizar_siar(dias: int | None = None, avisar: Callable[[str], None] = print) -> int:
    """Descarga de SiAR hasta ayer. Devuelve las lecturas guardadas o corregidas."""
    if not settings.siar_token:
        raise TareaError("Falta SIAR_TOKEN en el fichero .env")

    ayer = hoy() - timedelta(days=1)
    with SessionLocal() as session:
        estaciones = set(session.scalars(select(EstacionDB.codigo)))
        ultimas = dict(
            session.execute(
                select(LecturaDB.estacion_codigo, func.max(LecturaDB.fecha))
                .where(LecturaDB.fuente == "siar")
                .group_by(LecturaDB.estacion_codigo)
            ).all()
        )
    rangos = {
        codigo_siar: rango_a_pedir(ultimas.get(codigo), ayer, dias)
        for codigo_siar, codigo in siar.codigos_a_pedir(estaciones).items()
    }
    if not rangos:
        raise TareaError("No hay estaciones. Carga antes el histórico.")
    registros = sum((hasta - desde).days + 1 for desde, hasta in rangos.values())
    if registros > MAX_REGISTROS_DIA:
        raise TareaError(
            f"Serían {registros} registros y SiAR admite {MAX_REGISTROS_DIA} al día. "
            "Usa menos días."
        )

    lotes = siar.planificar(rangos)
    avisar(f"{len(rangos)} estaciones, {len(lotes)} lotes (como mucho uno por minuto lleno)")
    total = 0
    try:
        for numero, lecturas in enumerate(siar.descargar(settings.siar_token, lotes), 1):
            # Cada lote se confirma por separado para no perder lo ya descargado.
            with SessionLocal() as session, session.begin():
                total += guardar_lecturas_siar(session, lecturas)
            avisar(f"lote {numero}/{len(lotes)}: {len(lecturas)} lecturas")
    except siar.SiarError as error:
        raise TareaError(f"{error}. Guardadas antes del fallo: {total}") from None
    return total
