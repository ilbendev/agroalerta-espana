"""Descarga de SiAR los datos observados hasta ayer.

Uso:  docker compose exec api python -m scripts.actualizar_siar [--dias N]

Sin --dias continúa desde lo último guardado (30 días la primera vez).
Con --dias vuelve a pedir esa ventana completa.
"""

import argparse
from functools import partial

from app.sources import siar
from app.tareas import MAX_DIAS, TareaError, actualizar_siar, rango_a_pedir

__all__ = ["main", "rango_a_pedir"]


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--dias", type=int, choices=range(1, MAX_DIAS + 1), metavar=f"1-{MAX_DIAS}")
    dias = argumentos.parse_args().dias

    try:
        total = actualizar_siar(dias, avisar=partial(print, flush=True))
    except TareaError as error:
        raise SystemExit(str(error)) from None
    print(f"Guardadas o actualizadas: {total}. Fuente: {siar.ATRIBUCION}")


if __name__ == "__main__":
    main()
