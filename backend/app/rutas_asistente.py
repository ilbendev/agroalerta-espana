"""Ruta del asistente. Cada persona usa su propia clave de Anthropic."""

import logging
import re
from collections.abc import Callable
from typing import Annotated, Any, Literal

import anthropic
import httpx2
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from . import asistente
from .rutas import Db
from .rutas_auth import Usuario
from .rutas_prevision import Hoy

router = APIRouter(prefix="/asistente", tags=["asistente"])
log = logging.getLogger(__name__)

FORMATO_CLAVE = re.compile(r"sk-ant-[A-Za-z0-9_-]{8,300}")


class PreguntaIn(BaseModel):
    pregunta: str = Field(min_length=3, max_length=500)
    modelo: Literal["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"] = (
        "claude-opus-5-5"
    )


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
    fabrica: Annotated[Callable[[str], Any], Depends(fabrica_cliente)],
    # Sin validaciones aquí: un error de validación devolvería la clave en la respuesta.
    x_clave_anthropic: Annotated[str, Header()] = "",
) -> RespuestaOut:
    """La clave va en la cabecera `X-Clave-Anthropic` y no se guarda."""
    if not FORMATO_CLAVE.fullmatch(x_clave_anthropic):
        raise HTTPException(400, "Falta una clave de Anthropic válida (empieza por sk-ant-)")
    cliente = fabrica(x_clave_anthropic)
    try:
        r = asistente.preguntar(cliente, datos.modelo, datos.pregunta, db, usuario, dia)
    except asistente.ErrorAsistente as error:
        raise HTTPException(502, str(error)) from None
    except anthropic.APIError as error:
        # El mensaje es la respuesta de Anthropic, que no incluye la clave.
        log.warning("El asistente ha fallado: %s: %s", type(error).__name__, error.message)
        raise _error_de_anthropic(error) from None
    finally:
        cliente.close()
    return RespuestaOut(
        respuesta=r.texto, tokens_entrada=r.tokens_entrada, tokens_salida=r.tokens_salida
    )
