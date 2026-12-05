from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from . import seguridad
from .esquemas_usuarios import RegistroIn, TokenOut, UsuarioOut
from .orm import UsuarioDB
from .rutas import Db

router = APIRouter(prefix="/auth", tags=["cuentas"])
esquema_token = OAuth2PasswordBearer(tokenUrl="/auth/login")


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
    formulario: Annotated[OAuth2PasswordRequestForm, Depends()], db: Db
) -> TokenOut:
    """El campo `username` del formulario es el correo."""
    usuario = db.scalar(
        select(UsuarioDB).where(UsuarioDB.email == formulario.username.lower())
    )
    hash_guardado = usuario.hash if usuario else seguridad.HASH_SENUELO
    correcta = seguridad.verificar(formulario.password, hash_guardado)
    if usuario is None or not correcta:
        # El mismo mensaje en los dos casos.
        raise no_autorizado("Correo o contraseña incorrectos")
    return TokenOut(access_token=seguridad.crear_token(usuario.id))
