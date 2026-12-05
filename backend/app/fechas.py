from datetime import date, datetime
from zoneinfo import ZoneInfo


def hoy() -> date:
    # El contenedor va en UTC; el día que importa es el de Murcia.
    return datetime.now(ZoneInfo("Europe/Madrid")).date()
