from datetime import UTC, date, datetime, timedelta

import jwt
import pytest

from app.carga import guardar_estaciones, guardar_previsiones
from app.config import settings
from app.fechas import hoy
from app.main import app
from app.sources.modelos import Estacion, PrevisionDiaria

CLAVE = "una-clave-de-prueba"


def registrar(cliente, email="ana@agroalerta.es", clave=CLAVE):
    return cliente.post("/auth/registro", json={"email": email, "contrasena": clave})


def entrar(cliente, email="ana@agroalerta.es", clave=CLAVE):
    return cliente.post("/auth/login", data={"username": email, "password": clave})


def cabecera(cliente, email="ana@agroalerta.es"):
    registrar(cliente, email)
    return {"Authorization": f"Bearer {entrar(cliente, email).json()['access_token']}"}


@pytest.fixture
def estaciones(db):
    guardar_estaciones(
        db,
        [
            Estacion("ZZ01", "SIAM", "Uno", "Murcia", 37.9, -1.1, 40),
            Estacion("ZZ02", "SIAM", "Dos", "Lorca", 37.6, -1.7, 330),
        ],
    )


def test_registro_login_y_perfil(cliente):
    alta = registrar(cliente)
    auth = cabecera(cliente)

    assert alta.status_code == 201
    assert "hash" not in alta.json() and "contrasena" not in alta.json()
    assert cliente.get("/usuarios/me", headers=auth).json()["email"] == "ana@agroalerta.es"


def test_correo_repetido_sin_distinguir_mayusculas(cliente):
    registrar(cliente)

    assert registrar(cliente, "ANA@agroalerta.es").status_code == 409
    assert entrar(cliente, "Ana@AgroAlerta.es").status_code == 200


def test_contrasena_corta(cliente):
    assert registrar(cliente, clave="corta").status_code == 422


def test_credenciales_incorrectas_dan_el_mismo_mensaje(cliente):
    registrar(cliente)
    mala = entrar(cliente, clave="otra-clave-distinta")
    desconocido = entrar(cliente, email="nadie@agroalerta.es")

    assert mala.status_code == desconocido.status_code == 401
    assert mala.json() == desconocido.json()


@pytest.mark.parametrize(
    "token",
    [
        jwt.encode({"sub": "1", "exp": datetime.now(UTC) - timedelta(minutes=1)}, settings.jwt_secret),
        jwt.encode({"sub": "1", "exp": datetime.now(UTC) + timedelta(hours=1)}, "x" * 40),
        jwt.encode({"sub": "1"}, settings.jwt_secret),
        jwt.encode({"sub": "999999", "exp": datetime.now(UTC) + timedelta(hours=1)}, settings.jwt_secret),
        "no-es-un-token",
    ],
    ids=["caducado", "otra-firma", "sin-caducidad", "usuario-inexistente", "basura"],
)
def test_token_no_valido(cliente, token):
    respuesta = cliente.get("/usuarios/me", headers={"Authorization": f"Bearer {token}"})

    assert respuesta.status_code == 401


def test_sin_token(cliente):
    assert cliente.get("/usuarios/me").status_code == 401


def test_favoritas_son_privadas_y_se_pueden_repetir(cliente, estaciones):
    ana = cabecera(cliente)
    luis = cabecera(cliente, "luis@agroalerta.es")

    for _ in range(2):
        assert cliente.put("/usuarios/me/favoritas/zz01", headers=ana).status_code == 204

    assert len(cliente.get("/usuarios/me/favoritas", headers=ana).json()) == 1
    assert cliente.get("/usuarios/me/favoritas", headers=luis).json() == []

    for _ in range(2):
        assert cliente.delete("/usuarios/me/favoritas/ZZ01", headers=ana).status_code == 204
    assert cliente.get("/usuarios/me/favoritas", headers=ana).json() == []


def test_favorita_inexistente(cliente):
    auth = cabecera(cliente)

    assert cliente.put("/usuarios/me/favoritas/NOPE", headers=auth).status_code == 404


def test_umbral_fuera_de_rango(cliente):
    auth = cabecera(cliente)

    respuesta = cliente.put("/usuarios/me/umbrales", headers=auth, json={"umbral_calor": 5})

    assert respuesta.status_code == 422


def test_mis_riesgos_usan_mis_favoritas_y_mis_umbrales(db, cliente, estaciones):
    dia = date(2030, 1, 10)
    app.dependency_overrides[hoy] = lambda: dia
    guardar_previsiones(
        db, [PrevisionDiaria(c, dia, 4.0, 30.0, 0.0, 1.0) for c in ("ZZ01", "ZZ02")]
    )
    auth = cabecera(cliente)

    # Sin favoritas no se revisa ninguna estación.
    assert cliente.get("/usuarios/me/riesgos", headers=auth).json()["helada"]["estaciones"] == []

    cliente.put("/usuarios/me/favoritas/ZZ01", headers=auth)
    cliente.put("/usuarios/me/umbrales", headers=auth, json={"umbral_helada": 5})
    cuerpo = cliente.get("/usuarios/me/riesgos", headers=auth).json()

    assert [e["codigo"] for e in cuerpo["helada"]["estaciones"]] == ["ZZ01"]
    assert cuerpo["helada"]["umbral"] == 5
    assert cuerpo["calor"]["estaciones"] == []
