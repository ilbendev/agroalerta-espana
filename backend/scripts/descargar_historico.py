"""Descarga los CSV a data/ y muestra un resumen.

Uso, desde la carpeta backend:  python -m scripts.descargar_historico
"""

from pathlib import Path
from urllib.request import urlopen

from app.sources import carm

DESTINO = Path(__file__).resolve().parents[2] / "data"


def descargar(url: str) -> bytes:
    fichero = DESTINO / url.rsplit("/", 1)[-1]
    if not fichero.exists():
        with urlopen(url, timeout=90) as respuesta:
            fichero.write_bytes(respuesta.read())
    return fichero.read_bytes()


def main() -> None:
    DESTINO.mkdir(exist_ok=True)
    estaciones = carm.leer_estaciones(descargar(carm.URL_ESTACIONES))
    print(f"Estaciones: {len(estaciones)}")
    for anio in carm.ANIOS_HISTORICO:
        lecturas = carm.leer_lecturas(descargar(carm.url_lecturas(anio)))
        desde = min(l.fecha for l in lecturas)
        hasta = max(l.fecha for l in lecturas)
        heladas = sum(1 for l in lecturas if l.temp_min is not None and l.temp_min < 0)
        print(f"{anio}: {len(lecturas)} lecturas, {desde} a {hasta}, {heladas} bajo cero")


if __name__ == "__main__":
    main()
