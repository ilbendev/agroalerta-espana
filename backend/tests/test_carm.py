from datetime import date

import pytest

from app.sources import carm

CABECERA = (
    '"FECHA";"EST";"MUNICIPIO";"PARAJE";"TMED";"TMAX";"TMIN";"HRMED";"HRMAX";'
    '"HRMIN";"PREC";"RADMED";"VVMED";"VVMAX";"DVMED";"ETO"\r\n'
)


def test_lee_decimales_con_coma_y_anio_de_dos_cifras():
    csv = CABECERA + (
        '01/01/19;"AL41";"Alhama";"La Calavera";6,61;17,95;-1,24;70,01;88,67;'
        "34,17;0;129,24;0,74;4,51;186,79;1,05\r\n"
    )

    [lectura] = carm.leer_lecturas(csv.encode("latin-1"))

    assert lectura.fecha == date(2019, 1, 1)
    assert lectura.estacion == "AL41"
    assert lectura.temp_min == -1.24
    assert lectura.precipitacion == 0.0
    assert lectura.evapotranspiracion == 1.05


def test_valor_vacio_se_lee_como_none():
    csv = CABECERA + '02/01/19;"AL41";"Águilas";"X";;;;;;;;;;;;\r\n'

    [lectura] = carm.leer_lecturas(csv.encode("latin-1"))

    assert lectura.temp_min is None


def test_lee_estaciones():
    csv = (
        '"CODEST","RED","PARAJE","MUNICIPIO","FECHA DE ALTA","LATITUD","LONGITUD","ALTITUD"\r\n'
        '"AL31","SIAR","Lebor","Totana",01/09/99,"37.73249722","-1.51313611",236\r\n'
    )

    [estacion] = carm.leer_estaciones(csv.encode("latin-1"))

    assert (estacion.codigo, estacion.red, estacion.altitud) == ("AL31", "SIAR", 236)
    assert estacion.longitud < 0


def test_rechaza_un_formato_distinto():
    with pytest.raises(ValueError):
        carm.leer_lecturas(b"fecha,tmed\r\n01/01/2000,6.6\r\n")
