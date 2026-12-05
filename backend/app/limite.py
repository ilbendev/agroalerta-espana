"""Límite de intentos de inicio de sesión, guardado en la base de datos."""

import hmac
from datetime import datetime, timedelta
from hashlib import sha256
from math import ceil

from sqlalchemy import delete, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .config import settings
from .orm import IntentoAccesoDB

VENTANA = timedelta(minutes=15)
MAX_POR_CUENTA = 5
MAX_POR_IP = 20


def _clave(*partes: str) -> str:
    # Hash con clave: sin el secreto no se pueden probar correos ni IP contra la tabla.
    texto = "\n".join(partes).encode()
    return hmac.new(settings.jwt_secret.encode(), texto, sha256).hexdigest()


def _sumar(db: Session, clave: str, ahora: datetime) -> tuple[int, datetime]:
    # Una sola sentencia: dos peticiones simultáneas no pueden leer el mismo total.
    sentencia = (
        insert(IntentoAccesoDB)
        .values(clave=clave, intentos=1, desde=ahora)
        .on_conflict_do_update(
            index_elements=[IntentoAccesoDB.clave],
            set_={"intentos": IntentoAccesoDB.intentos + 1},
        )
        .returning(IntentoAccesoDB.intentos, IntentoAccesoDB.desde)
    )
    intentos, desde = db.execute(sentencia).one()
    return intentos, desde


def reservar(db: Session, ip: str, email: str, ahora: datetime) -> int:
    """Cuenta el intento antes de comprobar la contraseña.

    Devuelve 0 si se puede continuar o los segundos que quedan de bloqueo.
    """
    db.execute(delete(IntentoAccesoDB).where(IntentoAccesoDB.desde <= ahora - VENTANA))
    espera = 0
    # Primero la IP: si ya está bloqueada, no se crean filas para más correos.
    for clave, tope in ((_clave(ip), MAX_POR_IP), (_clave(ip, email), MAX_POR_CUENTA)):
        intentos, desde = _sumar(db, clave, ahora)
        if intentos > tope:
            espera = ceil((desde + VENTANA - ahora).total_seconds())
            break
    db.commit()
    return espera


def acierto(db: Session, ip: str, email: str) -> None:
    """Un inicio correcto borra los fallos de esa cuenta y no cuenta para la IP."""
    # Mismo orden que en reservar (IP y después cuenta) para no bloquearse entre sí.
    db.execute(
        update(IntentoAccesoDB)
        .where(IntentoAccesoDB.clave == _clave(ip))
        .values(intentos=IntentoAccesoDB.intentos - 1)
    )
    db.execute(delete(IntentoAccesoDB).where(IntentoAccesoDB.clave == _clave(ip, email)))
    db.commit()
