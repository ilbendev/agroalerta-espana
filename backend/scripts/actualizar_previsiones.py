"""Descarga la previsión de todas las estaciones y la guarda.

Uso:  docker compose exec api python -m scripts.actualizar_previsiones
"""

from sqlalchemy import select

from app.carga import guardar_previsiones
from app.db import SessionLocal
from app.orm import EstacionDB
from app.sources import openmeteo
from app.sources.modelos import Estacion


def main() -> None:
    # Una sola transacción: si algo falla, se conserva la previsión anterior.
    with SessionLocal() as session, session.begin():
        estaciones = [
            Estacion(
                e.codigo, e.red, e.paraje, e.municipio, e.latitud, e.longitud, e.altitud
            )
            for e in session.scalars(select(EstacionDB).order_by(EstacionDB.codigo))
        ]
        if not estaciones:
            raise SystemExit("No hay estaciones. Carga antes el histórico.")
        total = guardar_previsiones(session, openmeteo.descargar_prevision(estaciones))
    print(f"{total} previsiones guardadas para {len(estaciones)} estaciones")


if __name__ == "__main__":
    main()
