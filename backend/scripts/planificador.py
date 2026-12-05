"""Mantiene los datos al día y envía las alertas. Se ejecuta como servicio.

Uso:  docker compose up -d planificador
"""

import logging
import time
from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy import func, select

from app import tareas
from app.alertas import enviar_alertas
from app.config import settings
from app.db import SessionLocal
from app.fechas import hoy
from app.horario import MADRID, pendientes
from app.orm import LecturaDB, PrevisionDB
from app.telegram import Telegram

PREVISION_CADUCA = timedelta(hours=6)
log = logging.getLogger("planificador")


def intentar(nombre: str, tarea: Callable[[], object]) -> None:
    """Un fallo se registra y no detiene las demás tareas."""
    try:
        log.info("%s: %s", nombre, tarea())
    except tareas.TareaError as error:
        log.warning("%s: %s", nombre, error)
    except Exception:
        log.exception("%s: ha fallado", nombre)


def alertas() -> str:
    if not settings.telegram_bot_token:
        return "sin TELEGRAM_BOT_TOKEN, no se envían"
    with SessionLocal() as session:
        enviados = enviar_alertas(session, Telegram(settings.telegram_bot_token), hoy())
    return f"{enviados} mensajes enviados"


def prevision_y_alertas() -> None:
    intentar("previsión", tareas.actualizar_previsiones)
    intentar("alertas", alertas)


def siar() -> None:
    if not settings.siar_token:
        log.info("siar: sin SIAR_TOKEN, se omite")
        return
    intentar("siar", lambda: tareas.actualizar_siar(avisar=log.info))


def atrasadas(ahora: datetime) -> list[str]:
    """Lo que conviene hacer nada más arrancar."""
    with SessionLocal() as session:
        prevision = session.scalar(select(func.max(PrevisionDB.actualizada_en)))
        observado = session.scalar(
            select(func.max(LecturaDB.fecha)).where(LecturaDB.fuente == "siar")
        )
    tocan = []
    if prevision is None or ahora - prevision > PREVISION_CADUCA:
        tocan.append("prevision")
    if observado is None or observado < hoy() - timedelta(days=1):
        tocan.append("siar")
    return tocan


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    acciones = {"prevision": prevision_y_alertas, "siar": siar}
    anterior = datetime.now(MADRID)
    por_hacer = atrasadas(anterior)
    log.info("En marcha. Pendiente al arrancar: %s", ", ".join(por_hacer) or "nada")
    while True:
        for tarea in por_hacer:
            acciones[tarea]()
        time.sleep(60)
        ahora = datetime.now(MADRID)
        por_hacer = pendientes(anterior, ahora)
        anterior = ahora


if __name__ == "__main__":
    main()
