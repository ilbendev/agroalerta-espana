from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from .consultas_riesgo import buscar_riesgos
from .esquemas import DiaPrevisto, PrevisionOut, RiesgosOut
from .fechas import hoy
from .orm import EstacionDB, PrevisionDB
from .riesgos import UMBRAL_CALOR, UMBRAL_HELADA, TipoRiesgo, hay_calor, hay_helada
from .rutas import Db, buscar_estacion
from .sources.openmeteo import ATRIBUCION, DIAS

router = APIRouter(tags=["previsión"])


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
    provincia: str | None = None,
) -> RiesgosOut:
    """Estaciones con al menos un día de riesgo en los próximos `dias` (hoy incluido)."""
    if umbral is None:
        umbral = UMBRAL_HELADA if tipo is TipoRiesgo.helada else UMBRAL_CALOR
    return buscar_riesgos(db, tipo, umbral, dia_actual, dias, provincia=provincia)
