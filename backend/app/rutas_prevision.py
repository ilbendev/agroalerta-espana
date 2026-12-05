from datetime import date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from .esquemas import (
    DiaEnRiesgo,
    DiaPrevisto,
    EstacionEnRiesgo,
    PrevisionOut,
    RiesgosOut,
)
from .orm import EstacionDB, PrevisionDB
from .riesgos import UMBRAL_CALOR, UMBRAL_HELADA, TipoRiesgo, hay_calor, hay_helada
from .rutas import Db, buscar_estacion
from .sources.openmeteo import ATRIBUCION, DIAS

router = APIRouter(tags=["previsión"])


def hoy() -> date:
    # El contenedor va en UTC; el día que importa es el de Murcia.
    return datetime.now(ZoneInfo("Europe/Madrid")).date()


Hoy = Annotated[date, Depends(hoy)]


@router.get("/estaciones/{codigo}/prevision", response_model=PrevisionOut)
def ver_prevision(
    estacion: Annotated[EstacionDB, Depends(buscar_estacion)],
    db: Db,
    dia_actual: Hoy,
    umbral_helada: float = UMBRAL_HELADA,
    umbral_calor: float = UMBRAL_CALOR,
) -> PrevisionOut:
    """Previsión desde hoy para una estación, con sus riesgos."""
    filas = db.scalars(
        select(PrevisionDB)
        .where(
            PrevisionDB.estacion_codigo == estacion.codigo,
            PrevisionDB.fecha >= dia_actual,
        )
        .order_by(PrevisionDB.fecha)
    ).all()
    return PrevisionOut(
        estacion=estacion.codigo,
        fuente=ATRIBUCION,
        # La más antigua, para no aparentar que está más al día de lo que está.
        actualizada_en=min((f.actualizada_en for f in filas), default=None),
        dias=[
            DiaPrevisto(
                fecha=f.fecha,
                temp_min=f.temp_min,
                temp_max=f.temp_max,
                precipitacion=f.precipitacion,
                evapotranspiracion=f.evapotranspiracion,
                riesgo_helada=hay_helada(f.temp_min, umbral_helada),
                riesgo_calor=hay_calor(f.temp_max, umbral_calor),
            )
            for f in filas
        ],
    )


@router.get("/riesgos", response_model=RiesgosOut)
def listar_riesgos(
    tipo: TipoRiesgo,
    db: Db,
    dia_actual: Hoy,
    dias: Annotated[int, Query(ge=1, le=DIAS)] = DIAS,
    umbral: float | None = None,
) -> RiesgosOut:
    """Estaciones con al menos un día de riesgo en los próximos `dias` (hoy incluido)."""
    helada = tipo is TipoRiesgo.helada
    if umbral is None:
        umbral = UMBRAL_HELADA if helada else UMBRAL_CALOR
    hasta = dia_actual + timedelta(days=dias - 1)

    filas = db.execute(
        select(PrevisionDB, EstacionDB)
        .join(EstacionDB, EstacionDB.codigo == PrevisionDB.estacion_codigo)
        .where(PrevisionDB.fecha.between(dia_actual, hasta))
        .order_by(EstacionDB.codigo, PrevisionDB.fecha)
    ).all()

    en_riesgo: dict[str, EstacionEnRiesgo] = {}
    for prevision, estacion in filas:
        temperatura = prevision.temp_min if helada else prevision.temp_max
        comprobar = hay_helada if helada else hay_calor
        if not comprobar(temperatura, umbral):
            continue
        entrada = en_riesgo.setdefault(
            estacion.codigo,
            EstacionEnRiesgo(
                codigo=estacion.codigo,
                paraje=estacion.paraje,
                municipio=estacion.municipio,
                dias=[],
            ),
        )
        entrada.dias.append(DiaEnRiesgo(fecha=prevision.fecha, temperatura=temperatura))

    return RiesgosOut(
        tipo=tipo,
        umbral=umbral,
        desde=dia_actual,
        hasta=hasta,
        fuente=ATRIBUCION,
        actualizada_en=min((p.actualizada_en for p, _ in filas), default=None),
        estaciones=list(en_riesgo.values()),
    )
