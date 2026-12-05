"""Enlace entre una cuenta y un chat de Telegram mediante un código de un solo uso."""

import secrets
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .orm import UsuarioDB

VALIDEZ = timedelta(minutes=15)


def crear_codigo(db: Session, usuario: UsuarioDB, ahora: datetime) -> str:
    usuario.telegram_codigo = secrets.token_urlsafe(16)
    usuario.telegram_codigo_caduca = ahora + VALIDEZ
    db.commit()
    return usuario.telegram_codigo


def vincular(db: Session, codigo: str, chat_id: int, ahora: datetime) -> bool:
    usuario = db.scalar(
        select(UsuarioDB).where(
            UsuarioDB.telegram_codigo == codigo,
            UsuarioDB.telegram_codigo_caduca > ahora,
        )
    )
    if usuario is None:
        return False
    usuario.telegram_chat_id = chat_id
    usuario.telegram_codigo = None
    usuario.telegram_codigo_caduca = None
    db.commit()
    return True


def desvincular_chat(db: Session, chat_id: int) -> int:
    """Devuelve cuántas cuentas estaban enlazadas con ese chat."""
    resultado = db.execute(
        update(UsuarioDB)
        .where(UsuarioDB.telegram_chat_id == chat_id)
        .values(telegram_chat_id=None)
    )
    db.commit()
    return resultado.rowcount


def esta_vinculado(db: Session, chat_id: int) -> bool:
    consulta = select(UsuarioDB.id).where(UsuarioDB.telegram_chat_id == chat_id).limit(1)
    return db.scalar(consulta) is not None
