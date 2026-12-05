import json
import logging
from datetime import date
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from sqlalchemy import select

from app import asistente
from app.carga import guardar_estaciones, guardar_previsiones
from app.fechas import hoy
from app.main import app
from app.orm import UsuarioDB
from app.rutas_asistente import crear_cliente, fabrica_cliente
from app.sources.modelos import Estacion, PrevisionDiaria

CLAVE = "sk-ant-clave-inventada-para-tests"
DIA = date(2030, 1, 10)


def texto(contenido):
    return SimpleNamespace(type="text", text=contenido)


def uso(nombre, **datos):
    return SimpleNamespace(type="tool_use", id=f"id-{nombre}", name=nombre, input=datos)


def mensaje(motivo, *bloques):
    consumo = SimpleNamespace(input_tokens=100, output_tokens=20)
    return SimpleNamespace(stop_reason=motivo, content=list(bloques), usage=consumo)


class ClienteFalso:
    """Devuelve respuestas preparadas y apunta lo que se le pide. No usa la red."""

    def __init__(self, *respuestas):
        self.respuestas = list(respuestas)
        self.peticiones = []
        self.claves = []
        self.messages = self
        self.beta = SimpleNamespace(messages=self)

    def create(self, **peticion):
        self.peticiones.append(peticion)
        siguiente = self.respuestas.pop(0)
        if isinstance(siguiente, Exception):
            raise siguiente
        return siguiente

    def close(self):
        pass


@pytest.fixture
def sesion(db, cliente):
    app.dependency_overrides[hoy] = lambda: DIA
    guardar_estaciones(db, [Estacion("ZZ01", "SIAM", "El Paraje", "Águilas", 37.4, -1.6, 20)])
    guardar_previsiones(db, [PrevisionDiaria("ZZ01", DIA, 1.0, 20.0, 0.0, 1.0)])
    datos = {"email": "ana@agroalerta.es", "contrasena": "una-clave-de-prueba"}
    cliente.post("/auth/registro", json=datos)
    token = cliente.post(
        "/auth/login", data={"username": datos["email"], "password": datos["contrasena"]}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def simular(*respuestas):
    falso = ClienteFalso(*respuestas)

    def fabrica(clave):
        falso.claves.append(clave)
        return falso

    app.dependency_overrides[fabrica_cliente] = lambda: fabrica
    return falso


def preguntar(cliente, sesion, clave=CLAVE, **datos):
    cuerpo = {"pregunta": "¿Habrá heladas?", **datos}
    cabeceras = {**sesion, "X-Clave-Anthropic": clave}
    return cliente.post("/asistente", json=cuerpo, headers=cabeceras)


def test_consulta_los_datos_y_responde(cliente, sesion):
    falso = simular(
        mensaje("tool_use", uso("buscar_riesgos", tipo="helada", umbral=None, solo_favoritas=False)),
        mensaje("end_turn", texto("Sí, en Águilas.")),
    )

    respuesta = preguntar(cliente, sesion)

    assert respuesta.json() == {
        "respuesta": "Sí, en Águilas.",
        "tokens_entrada": 200,
        "tokens_salida": 40,
    }
    assert falso.claves == [CLAVE]
    resultado = falso.peticiones[1]["messages"][-1]["content"][0]
    assert json.loads(resultado["content"])["estaciones"][0]["codigo"] == "ZZ01"
    # El correo no sale hacia el proveedor.
    assert "ana@agroalerta.es" not in str(falso.peticiones)


@pytest.mark.parametrize("clave", ["", "otra-cosa", "sk-ant-con espacios dentro"])
def test_sin_clave_propia_no_se_crea_ningun_cliente(cliente, sesion, clave):
    falso = simular()

    assert preguntar(cliente, sesion, clave=clave).status_code == 400
    assert falso.claves == []


def test_necesita_sesion(cliente):
    falso = simular()

    assert preguntar(cliente, {}).status_code == 401
    assert falso.claves == []


def test_solo_los_modelos_permitidos(cliente, sesion):
    simular()

    assert preguntar(cliente, sesion, modelo="otro-modelo").status_code == 422


@pytest.mark.parametrize(
    ("modelo", "con_relevo"), [("claude-opus-5-5", True), ("claude-haiku-5-5", False)]
)
def test_relevo_solo_en_los_modelos_que_lo_admiten(cliente, sesion, modelo, con_relevo):
    falso = simular(mensaje("end_turn", texto("Hola")))

    preguntar(cliente, sesion, modelo=modelo)

    assert ("fallbacks" in falso.peticiones[0]) is con_relevo


def test_clave_rechazada_no_cierra_la_sesion_ni_se_registra(cliente, sesion, caplog):
    peticion = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    rechazo = anthropic.AuthenticationError(
        "invalid x-api-key", response=httpx2.Response(401, request=peticion), body=None
    )
    simular(rechazo)

    with caplog.at_level(logging.DEBUG):
        respuesta = preguntar(cliente, sesion)

    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "La clave de Anthropic no es válida"
    assert CLAVE not in caplog.text and CLAVE not in respuesta.text


@pytest.mark.parametrize(
    ("detalle", "esperado"),
    [
        ("Your credit balance is too low", "Tu cuenta de Anthropic no tiene saldo suficiente"),
        ("tools.0: invalid schema", "Anthropic ha rechazado la petición"),
    ],
)
def test_solo_habla_de_saldo_si_falta_saldo(cliente, sesion, detalle, esperado):
    peticion = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    respuesta = httpx2.Response(400, request=peticion)
    simular(anthropic.BadRequestError(detalle, response=respuesta, body=None))

    assert preguntar(cliente, sesion).json()["detail"] == esperado


@pytest.mark.parametrize("motivo", ["refusal", "max_tokens"])
def test_respuestas_que_no_se_ensenan(cliente, sesion, motivo):
    simular(mensaje(motivo))

    assert preguntar(cliente, sesion).status_code == 502


def test_el_numero_de_consultas_tiene_tope(cliente, sesion):
    bucle = mensaje("tool_use", uso("buscar_estaciones", texto=""))
    falso = simular(*[bucle] * 10)

    assert preguntar(cliente, sesion).status_code == 502
    assert len(falso.peticiones) == asistente.MAX_VUELTAS


def test_herramientas(db, sesion):
    usuario = db.scalar(select(UsuarioDB).where(UsuarioDB.email == "ana@agroalerta.es"))

    def usar(nombre, **datos):
        return json.loads(asistente.ejecutar(nombre, datos, db, usuario, DIA))

    assert usar("buscar_estaciones", texto="aguilas")[0]["codigo"] == "ZZ01"
    assert usar("ver_prevision", codigo="zz01")["dias"][0]["riesgo_helada"] is True
    assert usar("ver_lecturas", codigo="ZZ01", dias=500) == []
    # Sin favoritas no se revisa ninguna estación.
    sin = usar("buscar_riesgos", tipo="helada", umbral=None, solo_favoritas=True)
    assert sin["estaciones"] == []
    with pytest.raises(ValueError):
        usar("ver_prevision", codigo="NOPE")
    with pytest.raises(ValueError):
        usar("buscar_riesgos", tipo="calor", umbral=2, solo_favoritas=False)


def test_solo_se_envia_la_clave_de_la_persona(monkeypatch):
    for variable in (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_PROFILE",
        "ANTHROPIC_FEDERATION_RULE_ID",
        "ANTHROPIC_ORGANIZATION_ID",
        "ANTHROPIC_IDENTITY_TOKEN",
    ):
        monkeypatch.setenv(variable, "credencial-del-servidor")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://otro.example")
    enviadas = []

    def rechazar(peticion):
        enviadas.append(peticion)
        return httpx2.Response(401, json={})

    cliente = crear_cliente(CLAVE, httpx2.Client(transport=httpx2.MockTransport(rechazar)))
    with pytest.raises(anthropic.AuthenticationError):
        cliente.messages.create(
            model="claude-haiku-5-5",
            max_tokens=5,
            messages=[{"role": "user", "content": "hola"}],
        )

    [peticion] = enviadas
    assert peticion.url.host == "api.anthropic.com"
    assert peticion.headers.get_list("authorization") == [f"Bearer {CLAVE}"]
    assert "credencial-del-servidor" not in str(dict(peticion.headers))
