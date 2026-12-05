from datetime import date

from app.carga import guardar_estaciones, guardar_lecturas, guardar_lecturas_siar
from app.sources.modelos import Estacion, LecturaDiaria


def lectura(dia: int, minima: float) -> LecturaDiaria:
    return LecturaDiaria("ZZ01", date(2030, 1, dia), 8.0, 15.0, minima, 70.0, 0.0, 1.2)


def test_siar_se_corrige_pero_no_pisa_el_historico(db, cliente):
    guardar_estaciones(db, [Estacion("ZZ01", "SIAM", "Prueba", "Murcia", 37.9, -1.1, 40)])
    guardar_lecturas(db, [lectura(1, 1.0)])
    guardar_lecturas_siar(db, [lectura(2, 2.0)])

    cambiadas = guardar_lecturas_siar(db, [lectura(1, 9.0), lectura(2, 3.0)])
    filas = cliente.get("/estaciones/ZZ01/lecturas").json()

    assert cambiadas == 1
    assert [(f["fuente"], f["temp_min"]) for f in filas] == [("carm", 1.0), ("siar", 3.0)]
    assert "SiAR" in filas[1]["credito"]
