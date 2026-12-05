"""Envía ahora las alertas pendientes, sin esperar al planificador.

Uso:  docker compose exec planificador python -m scripts.enviar_alertas
"""

from app.alertas import enviar_alertas
from app.config import settings
from app.db import SessionLocal
from app.fechas import hoy
from app.telegram import Telegram


def main() -> None:
    if not settings.telegram_bot_token:
        raise SystemExit("Falta TELEGRAM_BOT_TOKEN en el fichero .env")
    with SessionLocal() as session:
        enviados = enviar_alertas(session, Telegram(settings.telegram_bot_token), hoy())
    print(f"{enviados} mensajes enviados")


if __name__ == "__main__":
    main()
