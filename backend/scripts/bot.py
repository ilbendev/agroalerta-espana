"""Escucha los mensajes que llegan al bot de Telegram. Se ejecuta como servicio.

Uso:  docker compose up -d bot

Solo puede haber una copia escuchando con el mismo token.
"""

import logging
import time
from datetime import UTC, datetime

from app.config import settings
from app.db import SessionLocal
from app.mensajes_bot import atender
from app.telegram import Telegram, TelegramError

log = logging.getLogger("bot")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    if not settings.telegram_bot_token:
        log.info("Sin TELEGRAM_BOT_TOKEN: el bot no arranca")
        return

    telegram = Telegram(settings.telegram_bot_token)
    siguiente, pausa = 0, 5
    log.info("Escuchando mensajes")
    while True:
        try:
            novedades = telegram.novedades(siguiente)
            pausa = 5
        except TelegramError as error:
            # 401 si el token está revocado; 404 si está mal escrito.
            if error.estado in (401, 404):
                # Se sale sin error para que Docker no lo reinicie una y otra vez.
                log.error("Telegram rechaza el token: revisa TELEGRAM_BOT_TOKEN")
                return
            log.warning("%s; reintento en %s s", error, pausa)
            time.sleep(pausa)
            pausa = min(pausa * 2, 60)
            continue

        for novedad in novedades:
            # Se avanza aunque falle, para no atascarse siempre en el mismo mensaje.
            siguiente = novedad["update_id"] + 1
            try:
                with SessionLocal() as session:
                    respuesta = atender(session, novedad, datetime.now(UTC))
                if respuesta:
                    telegram.enviar(*respuesta)
            except Exception:
                log.exception("No se pudo atender un mensaje")


if __name__ == "__main__":
    main()
