"""Guarda en la base de datos lo que devuelven las fuentes.

Se puede ejecutar varias veces: lo que ya existe no se duplica.
"""

from dataclasses import asdict, dataclass

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .orm import EstacionDB, LecturaDB
from .sources.modelos import Estacion, LecturaDiaria

TAMANIO_LOTE = 2000


@dataclass(frozen=True)
class ResultadoCarga:
    insertadas: int
    sin_estacion: int


def guardar_estaciones(session: Session, estaciones: list[Estacion]) -> None:
    if estaciones:
        sentencia = insert(EstacionDB).values([asdict(e) for e in estaciones])
        session.execute(sentencia.on_conflict_do_nothing(index_elements=["codigo"]))


def guardar_lecturas(session: Session, lecturas: list[LecturaDiaria]) -> ResultadoCarga:
    conocidas = {codigo for (codigo,) in session.query(EstacionDB.codigo)}
    filas = []
    sin_estacion = 0
    for lectura in lecturas:
        if lectura.estacion not in conocidas:
            sin_estacion += 1
            continue
        fila = asdict(lectura)
        fila["estacion_codigo"] = fila.pop("estacion")
        filas.append(fila)

    insertadas = 0
    for inicio in range(0, len(filas), TAMANIO_LOTE):
        sentencia = (
            insert(LecturaDB)
            .values(filas[inicio : inicio + TAMANIO_LOTE])
            .on_conflict_do_nothing(index_elements=["estacion_codigo", "fecha"])
            .returning(LecturaDB.id)
        )
        insertadas += len(session.execute(sentencia).all())
    return ResultadoCarga(insertadas, sin_estacion)
