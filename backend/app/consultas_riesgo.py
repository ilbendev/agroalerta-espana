"""Consulta de riesgos compartida entre la ruta pública y la de cada usuario."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .esquemas import DiaEnRiesgo, EstacionEnRiesgo, RiesgosOut
from .orm import EstacionDB, PrevisionDB
from .riesgos import TipoRiesgo, hay_calor, hay_helada
from .sources.openmeteo import ATRIBUCION


def buscar_riesgos(
    db: Session,
    tipo: TipoRiesgo,
    umbral: float,
    desde: date,
    dias: int,
    codigos: list[str] | None = None,
    provincia: str | None = None,
) -> RiesgosOut:
    """`codigos=None` revisa todas las estaciones; una lista vacía, ninguna."""
    hasta = desde + timedelta(days=dias - 1)
    consulta = (
        select(PrevisionDB, EstacionDB)
        .join(EstacionDB, EstacionDB.codigo == PrevisionDB.estacion_codigo)
        .where(PrevisionDB.fecha.between(desde, hasta))
        .order_by(EstacionDB.codigo, PrevisionDB.fecha)
    )
    if codigos is not None:
        consulta = consulta.where(EstacionDB.codigo.in_(codigos))
    if provincia:
        consulta = consulta.where(EstacionDB.provincia == provincia)
    filas = db.execute(consulta).all()

    helada = tipo is TipoRiesgo.helada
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
                provincia=estacion.provincia,
                dias=[],
            ),
        )
        entrada.dias.append(DiaEnRiesgo(fecha=prevision.fecha, temperatura=temperatura))

    return RiesgosOut(
        tipo=tipo,
        umbral=umbral,
        desde=desde,
        hasta=hasta,
        fuente=ATRIBUCION,
        actualizada_en=min((p.actualizada_en for p, _ in filas), default=None),
        estaciones=list(en_riesgo.values()),
    )
