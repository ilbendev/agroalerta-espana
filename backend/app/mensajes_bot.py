"""Qué hace el bot con cada mensaje que recibe."""

from datetime import datetime

from sqlalchemy.orm import Session

from . import vinculos

AYUDA = (
    "Soy el bot de AgroAlerta España. Para recibir avisos, entra en la web, "
    "pulsa «Conectar Telegram» y abre el enlace. Con /stop dejas de recibirlos."
)


def responder(db: Session, texto: str, chat_id: int, ahora: datetime) -> str:
    orden, _, argumento = texto.strip().partition(" ")
    if orden == "/stop":
        if vinculos.desvincular_chat(db, chat_id):
            return "Hecho. No recibirás más avisos."
        return "Este chat no estaba conectado a ninguna cuenta."
    if orden == "/start" and argumento:
        if vinculos.vincular(db, argumento, chat_id, ahora):
            return "Conectado. Te avisaré de heladas y calor en tus estaciones favoritas."
        # Telegram puede repetir un mensaje ya atendido.
        if vinculos.esta_vinculado(db, chat_id):
            return "Este chat ya está conectado."
        return "El enlace ha caducado o ya se usó. Pide otro desde la web."
    return AYUDA


def atender(db: Session, novedad: dict, ahora: datetime) -> tuple[int, str] | None:
    """Devuelve (chat, respuesta), o None si no hay que contestar."""
    mensaje = novedad.get("message") or {}
    chat = mensaje.get("chat") or {}
    # Solo conversaciones privadas: en un grupo vería los avisos cualquiera.
    if chat.get("type") != "private" or not mensaje.get("text"):
        return None
    return chat["id"], responder(db, mensaje["text"], chat["id"], ahora)
