from collections.abc import Sequence
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .esquemas import EstacionOut, LecturaOut
from .orm import EstacionDB, LecturaDB

router = APIRouter(prefix="/estaciones", tags=["estaciones"])
Db = Annotated[Session, Depends(get_db)]


def buscar_estacion(codigo: str, db: Db) -> EstacionDB:
    estacion = db.get(EstacionDB, codigo.upper())
    if estacion is None:
        raise HTTPException(404, "Estación no encontrada")
    return estacion


@router.get("", response_model=list[EstacionOut])
def listar_estaciones(db: Db) -> Sequence[EstacionDB]:
    return db.scalars(select(EstacionDB).order_by(EstacionDB.codigo)).all()


@router.get("/{codigo}", response_model=EstacionOut)
def ver_estacion(estacion: Annotated[EstacionDB, Depends(buscar_estacion)]) -> EstacionDB:
    return estacion


@router.get("/{codigo}/lecturas", response_model=list[LecturaOut])
def listar_lecturas(
    estacion: Annotated[EstacionDB, Depends(buscar_estacion)],
    db: Db,
    desde: date | None = None,
    hasta: date | None = None,
    limite: Annotated[int, Query(ge=1, le=1100)] = 366,
) -> Sequence[LecturaDB]:
    """Como máximo `limite` lecturas, en orden de fecha.

    Sin `desde` devuelve las más recientes.
    """
    if desde and hasta and desde > hasta:
        raise HTTPException(422, "'desde' no puede ser posterior a 'hasta'")

    consulta = select(LecturaDB).where(LecturaDB.estacion_codigo == estacion.codigo)
    if desde:
        consulta = consulta.where(LecturaDB.fecha >= desde)
    if hasta:
        consulta = consulta.where(LecturaDB.fecha <= hasta)
    if desde:
        return db.scalars(consulta.order_by(LecturaDB.fecha).limit(limite)).all()
    recientes = db.scalars(consulta.order_by(LecturaDB.fecha.desc()).limit(limite)).all()
    return recientes[::-1]
