"""Reglas de riesgo. Los umbrales son valores orientativos, no consejo agronómico."""

from enum import StrEnum

# Aire a 2 m: se avisa a 2 °C porque a ras de suelo suele hacer más frío.
UMBRAL_HELADA = 2.0
UMBRAL_CALOR = 38.0


class TipoRiesgo(StrEnum):
    helada = "helada"
    calor = "calor"


def hay_helada(temp_min: float | None, umbral: float = UMBRAL_HELADA) -> bool:
    return temp_min is not None and temp_min <= umbral


def hay_calor(temp_max: float | None, umbral: float = UMBRAL_CALOR) -> bool:
    return temp_max is not None and temp_max >= umbral
