"""Descarga de SiAR los datos observados hasta ayer.

Uso:  docker compose exec api python -m scripts.actualizar_siar [--dias N]

Sin --dias continúa desde lo último guardado (30 días la primera vez).
Con --dias vuelve a pedir esa ventana completa.
"""

import argparse
from datetime import date, timedelta

from sqlalchemy import func, select

from app.carga import guardar_lecturas_siar
from app.config import settings
from app.db import SessionLocal
from app.orm import EstacionDB, LecturaDB
from app.rutas_prevision import hoy
from app.sources import siar

DIAS_INICIALES = 30
# SiAR admite 10.000 registros al día: 32 estaciones x 280 días = 8.960.
MAX_DIAS = 280


def rango_a_pedir(ultima: date | None, ayer: date, dias: int | None) -> tuple[date, date]:
    inicio = ayer - timedelta(days=(dias or DIAS_INICIALES) - 1)
    # Se repite el último día guardado porque SiAR puede corregirlo al validarlo.
    if dias is None and ultima is not None:
        inicio = max(inicio, min(ultima, ayer))
    return inicio, ayer


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--dias", type=int, choices=range(1, MAX_DIAS + 1), metavar=f"1-{MAX_DIAS}")
    dias = argumentos.parse_args().dias

    if not settings.siar_token:
        raise SystemExit("Falta SIAR_TOKEN en el fichero .env")

    ayer = hoy() - timedelta(days=1)
    with SessionLocal() as session:
        estaciones = set(session.scalars(select(EstacionDB.codigo)))
        ultimas = dict(
            session.execute(
                select(LecturaDB.estacion_codigo, func.max(LecturaDB.fecha))
                .where(LecturaDB.fuente == "siar")
                .group_by(LecturaDB.estacion_codigo)
            ).all()
        )
    rangos = {
        codigo_siar: rango_a_pedir(ultimas.get(codigo), ayer, dias)
        for codigo, codigo_siar in siar.EQUIVALENCIAS.items()
        if codigo in estaciones
    }
    if not rangos:
        raise SystemExit("No hay estaciones. Carga antes el histórico.")

    lotes = siar.planificar(rangos)
    print(f"{len(rangos)} estaciones, {len(lotes)} lotes (como mucho uno por minuto lleno)")
    total = 0
    try:
        for numero, lecturas in enumerate(siar.descargar(settings.siar_token, lotes), 1):
            # Cada lote se confirma por separado para no perder lo ya descargado.
            with SessionLocal() as session, session.begin():
                total += guardar_lecturas_siar(session, lecturas)
            print(f"lote {numero}/{len(lotes)}: {len(lecturas)} lecturas", flush=True)
    except siar.SiarError as error:
        raise SystemExit(f"{error}. Guardadas antes del fallo: {total}") from None
    print(f"Guardadas o actualizadas: {total}. Fuente: {siar.ATRIBUCION}")


if __name__ == "__main__":
    main()
