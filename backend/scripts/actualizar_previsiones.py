"""Descarga la previsión de todas las estaciones y la guarda.

Uso:  docker compose exec api python -m scripts.actualizar_previsiones
"""

from app.tareas import TareaError, actualizar_previsiones


def main() -> None:
    try:
        total, estaciones = actualizar_previsiones()
    except TareaError as error:
        raise SystemExit(str(error)) from None
    print(f"{total} previsiones guardadas para {estaciones} estaciones")


if __name__ == "__main__":
    main()
