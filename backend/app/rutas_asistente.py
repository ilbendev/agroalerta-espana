"""Rutas del asistente. Cada persona usa su propia clave del proveedor que elija."""

import logging
import re
from collections.abc import Callable
from typing import Annotated, Any, Literal

import anthropic
import httpx2
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from . import asistente
from .proveedores import COMPATIBLES, ClienteCompatible, ErrorProveedor
from .rutas import Db
from .rutas_auth import Usuario
from .rutas_prevision import Hoy

router = APIRouter(prefix="/asistente", tags=["asistente"])
log = logging.getLogger(__name__)

FORMATO_CLAVE = re.compile(r"sk-ant-[A-Za-z0-9_-]{8,300}")
# Sin espacios ni saltos de línea, que no pueden ir en una cabecera.
FORMATO_CLAVE_OTRA = re.compile(r"[A-Za-z0-9_.-]{8,300}")

Nombre = Literal[
    "anthropic", "openai", "google", "mistral", "groq", "openrouter", "deepseek", "xai"
]


class PreguntaIn(BaseModel):
    pregunta: str = Field(min_length=3, max_length=500)
    proveedor: Nombre = "anthropic"
    modelo: str | None = Field(None, max_length=100, pattern=r"^[A-Za-z0-9._:/@-]+$")


class ProveedorIn(BaseModel):
    proveedor: Nombre


class ModelosOut(BaseModel):
    modelos: list[str]


class RespuestaOut(BaseModel):
    respuesta: str
    tokens_entrada: int
    tokens_salida: int


def crear_cliente(clave: str, http: httpx2.Client | None = None) -> anthropic.Anthropic:
    # La clave y la dirección van explícitas: nunca se usan las del servidor.
    # `http` solo lo usan los tests para ver qué se enviaría.
    return anthropic.Anthropic(
        api_key=clave,
        base_url="https://api.anthropic.com",
        timeout=50,
        max_retries=1,
        http_client=http,
    )


def fabrica_cliente() -> Callable[[str], Any]:
    """Como dependencia, para sustituirla en los tests."""
    return crear_cliente


def fabrica_compatible() -> Callable[[str, str], Any]:
    return lambda proveedor, clave: ClienteCompatible(COMPATIBLES[proveedor], clave)


Fabrica = Annotated[Callable[[str], Any], Depends(fabrica_cliente)]
FabricaCompatible = Annotated[Callable[[str, str], Any], Depends(fabrica_compatible)]
# Sin validaciones aquí: un error de validación devolvería la clave en la respuesta.
Clave = Annotated[str, Header(alias="X-Clave-IA")]


def _comprobar_clave(proveedor: str, clave: str) -> None:
    if proveedor == "anthropic":
        if not FORMATO_CLAVE.fullmatch(clave):
            raise HTTPException(400, "Falta una clave de Anthropic válida (empieza por sk-ant-)")
    elif not FORMATO_CLAVE_OTRA.fullmatch(clave):
        raise HTTPException(400, f"Falta una clave de {COMPATIBLES[proveedor].nombre} válida")


def _error_de_anthropic(error: anthropic.APIError) -> HTTPException:
    # Nunca se responde 401: la web lo entendería como sesión caducada.
    casos: list[tuple[type[anthropic.APIError], int, str]] = [
        (anthropic.AuthenticationError, 400, "La clave de Anthropic no es válida"),
        (anthropic.PermissionDeniedError, 400, "Tu clave no tiene permiso para esta petición"),
        (anthropic.RateLimitError, 429, "Tu cuenta de Anthropic ha llegado a su límite"),
        (anthropic.BadRequestError, 400, "Anthropic ha rechazado la petición"),
        (anthropic.APITimeoutError, 504, "Anthropic ha tardado demasiado en responder"),
        (anthropic.APIConnectionError, 502, "No se pudo conectar con Anthropic"),
    ]
    sin_saldo = "credit balance" in error.message.lower()
    if isinstance(error, anthropic.BadRequestError) and sin_saldo:
        return HTTPException(400, "Tu cuenta de Anthropic no tiene saldo suficiente")
    for clase, estado, mensaje in casos:
        if isinstance(error, clase):
            return HTTPException(estado, mensaje)
    return HTTPException(502, "Anthropic ha respondido con un error")


@router.post("", response_model=RespuestaOut)
def preguntar(
    datos: PreguntaIn,
    usuario: Usuario,
    db: Db,
    dia: Hoy,
    fabrica: Fabrica,
    compatible: FabricaCompatible,
    clave: Clave = "",
) -> RespuestaOut:
    """La clave va en la cabecera `X-Clave-IA` y no se guarda."""
    _comprobar_clave(datos.proveedor, clave)
    anthropic_ = datos.proveedor == "anthropic"
    if anthropic_:
        modelo = datos.modelo or asistente.MODELOS[0]
        if modelo not in asistente.MODELOS:
            raise HTTPException(422, "Modelo de Anthropic no disponible")
    elif not datos.modelo:
        raise HTTPException(422, "Falta el modelo")
    else:
        modelo = datos.modelo

    cliente = fabrica(clave) if anthropic_ else compatible(datos.proveedor, clave)
    hacer = asistente.preguntar if anthropic_ else asistente.preguntar_compatible
    try:
        r = hacer(cliente, modelo, datos.pregunta, db, usuario, dia)
    except asistente.ErrorAsistente as error:
        raise HTTPException(502, str(error)) from None
    except ErrorProveedor as error:
        log.warning("El asistente ha fallado: %s", error.mensaje)
        raise HTTPException(error.estado, error.mensaje) from None
    except anthropic.APIError as error:
        # El mensaje es la respuesta de Anthropic, que no incluye la clave.
        log.warning("El asistente ha fallado: %s: %s", type(error).__name__, error.message)
        raise _error_de_anthropic(error) from None
    finally:
        cliente.close()
    return RespuestaOut(
        respuesta=r.texto, tokens_entrada=r.tokens_entrada, tokens_salida=r.tokens_salida
    )


@router.post("/modelos", response_model=ModelosOut)
def listar_modelos(
    datos: ProveedorIn,
    usuario: Usuario,
    compatible: FabricaCompatible,
    clave: Clave = "",
) -> ModelosOut:
    """Los modelos que ofrece el proveedor a esa clave, para no escribirlos a mano."""
    _comprobar_clave(datos.proveedor, clave)
    if datos.proveedor == "anthropic":
        return ModelosOut(modelos=list(asistente.MODELOS))
    cliente = compatible(datos.proveedor, clave)
    try:
        return ModelosOut(modelos=cliente.modelos()[:500])
    except ErrorProveedor as error:
        raise HTTPException(error.estado, error.mensaje) from None
    finally:
        cliente.close()
