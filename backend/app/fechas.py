from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo


def hoy() -> date:
    # El contenedor va en UTC; el día que importa es el de España (península).
    return datetime.now(ZoneInfo("Europe/Madrid")).date()


def reloj() -> datetime:
    """El instante actual, como dependencia para poder fijarlo en los tests."""
    return datetime.now(UTC)
