"""Descarga el histórico y lo guarda en la base de datos.

Uso:  docker compose exec api python -m scripts.cargar_historico
"""

from app.carga import guardar_estaciones, guardar_lecturas
from app.db import SessionLocal
from app.sources import carm, espana
from scripts.descargar_historico import DESTINO, descargar


def main() -> None:
    DESTINO.mkdir(exist_ok=True)
    # session.begin() confirma al final y deshace todo si algo falla.
    with SessionLocal() as session, session.begin():
        guardar_estaciones(session, carm.leer_estaciones(descargar(carm.URL_ESTACIONES)))
        guardar_estaciones(session, espana.leer_estaciones())
        for anio in carm.ANIOS_HISTORICO:
            lecturas = carm.leer_lecturas(descargar(carm.url_lecturas(anio)))
            resultado = guardar_lecturas(session, lecturas)
            print(
                f"{anio}: {resultado.insertadas} insertadas, "
                f"{resultado.sin_estacion} descartadas por estación desconocida"
            )


if __name__ == "__main__":
    main()
