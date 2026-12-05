"""Contraseñas (Argon2) y tokens de sesión (JWT)."""

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from .config import settings

ALGORITMO = "HS256"
MINUTOS_SESION = 60

_hasher = PasswordHash.recommended()
# Se verifica contra este hash cuando el correo no existe, para que la respuesta
# tarde lo mismo y no revele qué cuentas hay.
HASH_SENUELO = _hasher.hash("contrasena-que-nadie-usa")


def cifrar(contrasena: str) -> str:
    return _hasher.hash(contrasena)


def verificar(contrasena: str, hash_guardado: str) -> bool:
    return _hasher.verify(contrasena, hash_guardado)


def crear_token(usuario_id: int) -> str:
    caduca = datetime.now(UTC) + timedelta(minutes=MINUTOS_SESION)
    return jwt.encode(
        {"sub": str(usuario_id), "exp": caduca}, settings.jwt_secret, ALGORITMO
    )


def leer_token(token: str) -> int:
    """Devuelve el id del usuario o lanza jwt.InvalidTokenError."""
    datos = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[ALGORITMO],
        options={"require": ["exp", "sub"]},
    )
    try:
        return int(datos["sub"])
    except ValueError:
        raise jwt.InvalidTokenError("sub no válido") from None
