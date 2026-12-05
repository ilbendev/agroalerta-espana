"""Qué tareas tocan entre dos momentos. Sin esperas ni efectos, para poder probarlo."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

MADRID = ZoneInfo("Europe/Madrid")

HORARIO = {
    # La previsión se descarga y, a continuación, se envían las alertas.
    "prevision": (time(7), time(13), time(19)),
    "siar": (time(9, 30),),
}


def pendientes(anterior: datetime, ahora: datetime) -> list[str]:
    """Tareas con alguna hora en el intervalo (anterior, ahora], sin repetirlas.

    Los dos momentos deben llevar zona horaria. Si el equipo ha estado dormido,
    cada tarea sale una sola vez.
    """
    tocan = []
    dia = anterior.astimezone(MADRID).date()
    while dia <= ahora.astimezone(MADRID).date():
        for tarea, horas in HORARIO.items():
            if tarea not in tocan and any(
                anterior < datetime.combine(dia, hora, MADRID) <= ahora for hora in horas
            ):
                tocan.append(tarea)
        dia += timedelta(days=1)
    return tocan
