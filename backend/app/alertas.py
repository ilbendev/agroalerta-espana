"""Envía a cada usuario los riesgos nuevos de sus estaciones favoritas."""

import logging
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .consultas_riesgo import buscar_riesgos
from .orm import AlertaEnviadaDB, FavoritaDB, UsuarioDB
from .riesgos import UMBRAL_CALOR, UMBRAL_HELADA, TipoRiesgo
from .sources.openmeteo import ATRIBUCION, DIAS
from .telegram import Telegram, TelegramError

log = logging.getLogger("alertas")

MAX_CARACTERES = 4000  # Telegram admite 4096 por mensaje.
TITULOS = {TipoRiesgo.helada: "❄️ Helada", TipoRiesgo.calor: "🔥 Calor"}
SEMANA = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
PIE = f"{ATRIBUCION}. Umbrales orientativos, no es consejo agronómico."


def _dia(fecha: date) -> str:
    return f"{SEMANA[fecha.weekday()]} {fecha.day}/{fecha.month}"


def _grados(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",") + " °C"


def trocear(bloques: list[str]) -> list[str]:
    """Junta los bloques en tantos mensajes como hagan falta."""
    mensajes = ["AgroAlerta España: riesgos previstos en tus estaciones"]
    for bloque in [*bloques, PIE]:
        if len(mensajes[-1]) + len(bloque) + 2 > MAX_CARACTERES:
            mensajes.append(bloque)
        else:
            mensajes[-1] += f"\n\n{bloque}"
    return mensajes


def preparar(db: Session, usuario: UsuarioDB, dia: date) -> tuple[list[str], list[AlertaEnviadaDB]]:
    """Bloques de texto y registros de los riesgos que aún no se han avisado."""
    codigos = list(
        db.scalars(
            select(FavoritaDB.estacion_codigo).where(FavoritaDB.usuario_id == usuario.id)
        )
    )
    avisadas = set(
        db.execute(
            select(
                AlertaEnviadaDB.estacion_codigo, AlertaEnviadaDB.fecha, AlertaEnviadaDB.tipo
            ).where(AlertaEnviadaDB.usuario_id == usuario.id, AlertaEnviadaDB.fecha >= dia)
        ).all()
    )
    umbrales = {
        TipoRiesgo.helada: usuario.umbral_helada,
        TipoRiesgo.calor: usuario.umbral_calor,
    }
    por_defecto = {TipoRiesgo.helada: UMBRAL_HELADA, TipoRiesgo.calor: UMBRAL_CALOR}

    bloques, registros = [], []
    for tipo, propio in umbrales.items():
        umbral = por_defecto[tipo] if propio is None else propio
        for estacion in buscar_riesgos(db, tipo, umbral, dia, DIAS, codigos).estaciones:
            nuevos = [
                d for d in estacion.dias if (estacion.codigo, d.fecha, tipo) not in avisadas
            ]
            if not nuevos:
                continue
            lineas = [f"{TITULOS[tipo]} · {estacion.paraje} ({estacion.municipio})"]
            lineas += [f"{_dia(d.fecha)}: {_grados(d.temperatura)}" for d in nuevos]
            bloques.append("\n".join(lineas))
            registros += [
                AlertaEnviadaDB(
                    usuario_id=usuario.id,
                    estacion_codigo=estacion.codigo,
                    fecha=d.fecha,
                    tipo=tipo,
                )
                for d in nuevos
            ]
    return bloques, registros


def enviar_alertas(db: Session, telegram: Telegram, dia: date) -> int:
    """Devuelve cuántos mensajes se han enviado."""
    ids = list(
        db.scalars(select(UsuarioDB.id).where(UsuarioDB.telegram_chat_id.is_not(None)))
    )
    enviados = 0
    for usuario_id in ids:
        usuario = db.get(UsuarioDB, usuario_id)
        bloques, registros = preparar(db, usuario, dia)
        if not bloques:
            continue
        try:
            for mensaje in trocear(bloques):
                telegram.enviar(usuario.telegram_chat_id, mensaje)
                enviados += 1
        except TelegramError as error:
            if error.estado == 403:
                # Han bloqueado el bot: se deja de intentar.
                usuario.telegram_chat_id = None
                db.commit()
            log.warning("No se pudo avisar al usuario %s: %s", usuario_id, error)
            continue
        # Solo se anotan si han salido; si fallan, se reintentan en la siguiente vuelta.
        db.add_all(registros)
        db.commit()
    return enviados
