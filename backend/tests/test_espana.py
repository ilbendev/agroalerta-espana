import json
from datetime import date

from app.carga import guardar_estaciones, guardar_previsiones
from app.fechas import hoy
from app.main import app
from app.sources import espana, openmeteo, siar
from app.sources.modelos import Estacion, PrevisionDiaria


def test_el_listado_cubre_toda_espana_sin_codigos_repetidos():
    estaciones = espana.leer_estaciones()
    codigos = [e.codigo for e in estaciones]

    assert len(codigos) == len(set(codigos))
    assert all(len(c) <= 10 for c in codigos)
    # Las 52 provincias menos Murcia, que viene de sus datos abiertos.
    assert len({e.provincia for e in estaciones}) == 51
    # Península, Baleares, Canarias, Ceuta y Melilla.
    assert all(27 < e.latitud < 44 and -19 < e.longitud < 5 for e in estaciones)


def test_los_codigos_nacionales_no_chocan_con_los_de_murcia():
    # "AL31" es una estación de Totana; la AL31 de SiAR es de Almería.
    assert siar.nuestro_codigo("AL31") == "S-AL31"
    assert siar.codigos_a_pedir({"AL31", "S-AL31"}) == {"MU02": "AL31", "AL31": "S-AL31"}


def test_siar_no_pide_demasiadas_estaciones_a_la_vez():
    dia = date(2030, 1, 1)
    lotes = siar.planificar({f"AB{i:02d}": (dia, dia) for i in range(100)})

    assert [len(l.codigos_siar) for l in lotes] == [40, 40, 20]


def test_la_prevision_se_pide_en_tandas():
    estaciones = [Estacion(f"Z{i}", "SiAR", "p", "m", 40.0, -3.0, 600) for i in range(250)]
    pedidas = []

    class Respuesta:
        def __init__(self, cuantas):
            self.cuantas = cuantas

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            diario = {"time": [], **{v: [] for v in openmeteo.VARIABLES}}
            return json.dumps([{"daily": diario}] * self.cuantas).encode()

    def abrir(url, timeout):
        cuantas = url.split("latitude=")[1].split("&")[0].count(",") + 1
        pedidas.append(cuantas)
        return Respuesta(cuantas)

    openmeteo.descargar_prevision(estaciones, abrir=abrir, esperar=lambda _: None)

    assert pedidas == [100, 100, 50]


def test_los_riesgos_se_pueden_filtrar_por_provincia(db, cliente):
    app.dependency_overrides[hoy] = lambda: date(2030, 1, 10)
    guardar_estaciones(
        db,
        [
            Estacion("ZZ01", "SiAR", "Uno", "Calamocha", 40.9, -1.3, 900, "Teruel"),
            Estacion("ZZ02", "SiAR", "Dos", "Lorca", 37.6, -1.7, 330),
        ],
    )
    guardar_previsiones(
        db,
        [PrevisionDiaria(c, date(2030, 1, 10), -3.0, 8.0, 0.0, 1.0) for c in ("ZZ01", "ZZ02")],
    )

    cuerpo = cliente.get("/riesgos", params={"tipo": "helada", "provincia": "Teruel"}).json()

    assert [(e["codigo"], e["provincia"]) for e in cuerpo["estaciones"]] == [("ZZ01", "Teruel")]
