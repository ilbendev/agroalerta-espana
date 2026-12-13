import json

import httpx2
import pytest

from app.main import app
from app.proveedores import COMPATIBLES, ClienteCompatible, ErrorProveedor
from app.rutas_asistente import fabrica_compatible

from test_asistente import sesion  # noqa: F401  (datos y sesión iniciada)

CLAVE = "clave-inventada-para-tests"


def simular(*respuestas):
    """Sustituye la red por respuestas preparadas y apunta lo que se envía."""
    pendientes, enviadas = list(respuestas), []

    def responder(peticion):
        enviadas.append(peticion)
        estado, cuerpo = pendientes.pop(0)
        return httpx2.Response(estado, json=cuerpo)

    def fabrica(proveedor, clave):
        http = httpx2.Client(transport=httpx2.MockTransport(responder))
        return ClienteCompatible(COMPATIBLES[proveedor], clave, http)

    app.dependency_overrides[fabrica_compatible] = lambda: fabrica
    return enviadas


def chat(mensaje, motivo="stop"):
    consumo = {"prompt_tokens": 50, "completion_tokens": 10}
    return 200, {"choices": [{"message": mensaje, "finish_reason": motivo}], "usage": consumo}


def preguntar(cliente, sesion, proveedor="openai", modelo="un-modelo", clave=CLAVE):
    cuerpo = {"pregunta": "¿Habrá heladas?", "proveedor": proveedor, "modelo": modelo}
    return cliente.post("/asistente", json=cuerpo, headers={**sesion, "X-Clave-IA": clave})


@pytest.mark.parametrize("proveedor", sorted(COMPATIBLES))
def test_cada_proveedor_recibe_su_clave_en_su_direccion(cliente, sesion, proveedor):
    enviadas = simular(chat({"role": "assistant", "content": "Hola"}))

    assert preguntar(cliente, sesion, proveedor).json()["respuesta"] == "Hola"

    [peticion] = enviadas
    assert str(peticion.url) == f"{COMPATIBLES[proveedor].url}/chat/completions"
    assert peticion.headers["authorization"] == f"Bearer {CLAVE}"
    assert CLAVE not in peticion.content.decode()


def test_usa_las_herramientas_y_responde(cliente, sesion):
    llamada = {
        "id": "c1",
        "type": "function",
        "function": {"name": "buscar_riesgos", "arguments": '{"tipo": "helada"}'},
    }
    enviadas = simular(
        chat({"role": "assistant", "content": None, "tool_calls": [llamada]}, "tool_calls"),
        chat({"role": "assistant", "content": "Sí, en Águilas."}),
    )

    respuesta = preguntar(cliente, sesion)

    assert respuesta.json() == {
        "respuesta": "Sí, en Águilas.",
        "tokens_entrada": 100,
        "tokens_salida": 20,
    }
    resultado = json.loads(enviadas[1].content)["messages"][-1]
    assert resultado["tool_call_id"] == "c1"
    assert json.loads(resultado["content"])["estaciones"][0]["codigo"] == "ZZ01"


@pytest.mark.parametrize(("estado", "esperado"), [(401, 400), (429, 429), (500, 502)])
def test_los_errores_se_explican_sin_cerrar_la_sesion(cliente, sesion, estado, esperado):
    simular((estado, {"error": f"clave {CLAVE} incorrecta"}))

    respuesta = preguntar(cliente, sesion)

    assert respuesta.status_code == esperado
    assert CLAVE not in respuesta.text


def test_fuera_de_anthropic_hace_falta_indicar_el_modelo(cliente, sesion):
    enviadas = simular()

    assert preguntar(cliente, sesion, modelo=None).status_code == 422
    assert enviadas == []


@pytest.mark.parametrize(
    ("proveedor", "clave"), [("inventado", CLAVE), ("openai", "con espacios dentro")]
)
def test_no_se_envia_nada_con_datos_que_no_valen(cliente, sesion, proveedor, clave):
    enviadas = simular()

    assert preguntar(cliente, sesion, proveedor, clave=clave).status_code in (400, 422)
    assert enviadas == []


def test_lista_los_modelos_del_proveedor(cliente, sesion):
    simular((200, {"data": [{"id": "models/b"}, {"id": "a"}]}))

    respuesta = cliente.post(
        "/asistente/modelos",
        json={"proveedor": "google"},
        headers={**sesion, "X-Clave-IA": CLAVE},
    )

    assert respuesta.json() == {"modelos": ["a", "b"]}


def test_las_herramientas_compatibles_no_usan_tipos_nulos():
    from app.asistente import herramientas_compatibles

    assert '"null"' not in json.dumps(herramientas_compatibles())


def test_no_sigue_redirecciones():
    def redirigir(peticion):
        return httpx2.Response(302, headers={"location": "https://otro.example/"})

    http = httpx2.Client(transport=httpx2.MockTransport(redirigir))
    with pytest.raises(ErrorProveedor):
        ClienteCompatible(COMPATIBLES["openai"], CLAVE, http).modelos()
