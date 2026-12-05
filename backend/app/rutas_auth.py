import logging
from datetime import datetime
from math import ceil
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from . import limite, seguridad
from .esquemas_usuarios import RegistroIn, TokenOut, UsuarioOut
from .fechas import reloj
from .orm import UsuarioDB
from .rutas import Db

router = APIRouter(prefix="/auth", tags=["cuentas"])
esquema_token = OAuth2PasswordBearer(tokenUrl="/auth/login")
log = logging.getLogger(__name__)


def no_autorizado(detalle: str) -> HTTPException:
    return HTTPException(401, detalle, headers={"WWW-Authenticate": "Bearer"})


def usuario_actual(token: Annotated[str, Depends(esquema_token)], db: Db) -> UsuarioDB:
    try:
        usuario = db.get(UsuarioDB, seguridad.leer_token(token))
    except jwt.InvalidTokenError:
        usuario = None
    if usuario is None:
        raise no_autorizado("Sesión no válida o caducada")
    return usuario


Usuario = Annotated[UsuarioDB, Depends(usuario_actual)]


@router.post("/registro", response_model=UsuarioOut, status_code=201)
def registrar(datos: RegistroIn, db: Db) -> UsuarioDB:
    usuario = UsuarioDB(email=datos.email, hash=seguridad.cifrar(datos.contrasena))
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Ya existe una cuenta con ese correo") from None
    return usuario


@router.post("/login", response_model=TokenOut)
def iniciar_sesion(
    formulario: Annotated[OAuth2PasswordRequestForm, Depends()],
    peticion: Request,
    db: Db,
    ahora: Annotated[datetime, Depends(reloj)],
) -> TokenOut:
    """El campo `username` del formulario es el correo."""
    email = formulario.username.lower()
    ip = peticion.client.host if peticion.client else ""
    # Se comprueba antes de mirar la contraseña, y también si el correo no existe.
    espera = limite.reservar(db, ip, email, ahora)
    if espera:
        log.warning("Inicio de sesión bloqueado desde %s", ip)
        minutos = ceil(espera / 60)
        raise HTTPException(
            429,
            f"Demasiados intentos. Vuelve a probar en {minutos} "
            f"{'minuto' if minutos == 1 else 'minutos'}",
            headers={"Retry-After": str(espera)},
        )
    usuario = db.scalar(select(UsuarioDB).where(UsuarioDB.email == email))
    hash_guardado = usuario.hash if usuario else seguridad.HASH_SENUELO
    correcta = seguridad.verificar(formulario.password, hash_guardado)
    if usuario is None or not correcta:
        # El mismo mensaje en los dos casos.
        raise no_autorizado("Correo o contraseña incorrectos")
    limite.acierto(db, ip, email)
    return TokenOut(access_token=seguridad.crear_token(usuario.id))
