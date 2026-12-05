from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException

from . import vinculos
from .config import settings
from .esquemas_usuarios import EnlaceTelegramOut
from .rutas import Db
from .rutas_auth import Usuario

router = APIRouter(prefix="/usuarios/me/telegram", tags=["mi cuenta"])


@router.post("", response_model=EnlaceTelegramOut)
def crear_enlace(usuario: Usuario, db: Db) -> EnlaceTelegramOut:
    """Enlace de un solo uso para conectar el chat de Telegram."""
    if not settings.telegram_bot_username:
        raise HTTPException(503, "Los avisos por Telegram no están configurados")
    codigo = vinculos.crear_codigo(db, usuario, datetime.now(UTC))
    return EnlaceTelegramOut(
        enlace=f"https://t.me/{settings.telegram_bot_username}?start={codigo}"
    )


@router.delete("", status_code=204)
def desvincular(usuario: Usuario, db: Db) -> None:
    usuario.telegram_chat_id = None
    usuario.telegram_codigo = None
    usuario.telegram_codigo_caduca = None
    db.commit()
