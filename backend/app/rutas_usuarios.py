from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from .consultas_riesgo import buscar_riesgos
from .esquemas import EstacionOut
from .esquemas_usuarios import MisRiesgosOut, UmbralesIn, UsuarioOut
from .orm import EstacionDB, FavoritaDB, UsuarioDB
from .riesgos import UMBRAL_CALOR, UMBRAL_HELADA, TipoRiesgo
from .rutas import Db, buscar_estacion
from .rutas_auth import Usuario
from .rutas_prevision import Hoy
from .sources.openmeteo import DIAS

# Todas las rutas actúan sobre el usuario del token, nunca sobre un id de la URL.
router = APIRouter(prefix="/usuarios/me", tags=["mi cuenta"])
Estacion = Annotated[EstacionDB, Depends(buscar_estacion)]


@router.get("", response_model=UsuarioOut)
def ver_perfil(usuario: Usuario) -> UsuarioDB:
    return usuario


@router.put("/umbrales", response_model=UsuarioOut)
def cambiar_umbrales(datos: UmbralesIn, usuario: Usuario, db: Db) -> UsuarioDB:
    """Sustituye los dos umbrales: el que no se envíe vuelve al valor por defecto."""
    usuario.umbral_helada = datos.umbral_helada
    usuario.umbral_calor = datos.umbral_calor
    db.commit()
    return usuario


@router.get("/favoritas", response_model=list[EstacionOut])
def listar_favoritas(usuario: Usuario, db: Db) -> Sequence[EstacionDB]:
    return db.scalars(
        select(EstacionDB)
        .join(FavoritaDB, FavoritaDB.estacion_codigo == EstacionDB.codigo)
        .where(FavoritaDB.usuario_id == usuario.id)
        .order_by(EstacionDB.codigo)
    ).all()


@router.put("/favoritas/{codigo}", status_code=204)
def anadir_favorita(usuario: Usuario, estacion: Estacion, db: Db) -> None:
    sentencia = insert(FavoritaDB).values(
        usuario_id=usuario.id, estacion_codigo=estacion.codigo
    )
    db.execute(sentencia.on_conflict_do_nothing())
    db.commit()


@router.delete("/favoritas/{codigo}", status_code=204)
def quitar_favorita(usuario: Usuario, estacion: Estacion, db: Db) -> None:
    db.execute(
        delete(FavoritaDB).where(
            FavoritaDB.usuario_id == usuario.id,
            FavoritaDB.estacion_codigo == estacion.codigo,
        )
    )
    db.commit()


@router.get("/riesgos", response_model=MisRiesgosOut)
def mis_riesgos(usuario: Usuario, db: Db, dia_actual: Hoy) -> MisRiesgosOut:
    """Riesgos de mis estaciones favoritas con mis umbrales."""
    codigos = [e.codigo for e in listar_favoritas(usuario, db)]
    helada = UMBRAL_HELADA if usuario.umbral_helada is None else usuario.umbral_helada
    calor = UMBRAL_CALOR if usuario.umbral_calor is None else usuario.umbral_calor
    return MisRiesgosOut(
        helada=buscar_riesgos(db, TipoRiesgo.helada, helada, dia_actual, DIAS, codigos),
        calor=buscar_riesgos(db, TipoRiesgo.calor, calor, dia_actual, DIAS, codigos),
    )
