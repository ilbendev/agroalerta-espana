"""Asistente que responde preguntas consultando los datos de la aplicación.

El modelo solo puede leer, con las herramientas de este módulo. Cada pregunta es
independiente y la conversación no se guarda.
"""

import json
import unicodedata
from dataclasses import dataclass
from datetime import date
from time import monotonic
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .consultas_riesgo import buscar_riesgos
from .esquemas import EstacionOut, LecturaOut
from .orm import EstacionDB, FavoritaDB, UsuarioDB
from .riesgos import UMBRAL_CALOR, UMBRAL_HELADA, TipoRiesgo
from .rutas import buscar_estacion, listar_lecturas
from .rutas_prevision import ver_prevision
from .sources.openmeteo import DIAS

# Los que puede elegir quien pregunta; paga con su propia clave.
MODELOS = ("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5")
# Si rechazan una petición por seguridad, la API la reintenta con otro modelo.
CON_RELEVO = ("claude-opus-5-5", "claude-sonnet-5-5")

MAX_VUELTAS = 5
# Tope de gasto por respuesta; incluye el razonamiento del modelo.
MAX_TOKENS = 8000
MAX_DIAS_LECTURAS = 31
# Con toda España, devolver todo saldría muy caro a quien paga la clave.
MAX_ESTACIONES = 40
# Pasado este tiempo no se hacen más llamadas; el proxy corta a los 300 segundos.
PLAZO = 190


class ErrorAsistente(Exception):
    """El modelo no ha dado una respuesta que se pueda enseñar."""


@dataclass
class Respuesta:
    texto: str
    tokens_entrada: int
    tokens_salida: int


def _herramienta(nombre: str, descripcion: str, parametros: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": nombre,
        "description": descripcion,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": parametros,
            "required": list(parametros),
            "additionalProperties": False,
        },
    }


HERRAMIENTAS = [
    _herramienta(
        "buscar_riesgos",
        f"Estaciones con riesgo de helada o de calor en los próximos {DIAS} días, con la "
        "fecha y la temperatura prevista. Úsala para saber dónde habrá riesgo.",
        {
            "tipo": {"type": "string", "enum": ["helada", "calor"]},
            "umbral": {
                "anyOf": [{"type": "number"}, {"type": "null"}],
                "description": "Temperatura en °C. null usa el umbral de la persona.",
            },
            "solo_favoritas": {"type": "boolean"},
            "provincia": {
                "anyOf": [{"type": "string"}, {"type": "null"}],
                "description": "Nombre de la provincia, como Murcia. null es toda España.",
            },
        },
    ),
    _herramienta(
        "buscar_estaciones",
        "Busca estaciones por provincia, municipio, paraje o código y devuelve sus "
        f"códigos. Devuelve como mucho {MAX_ESTACIONES}: concreta la búsqueda.",
        {"texto": {"type": "string"}},
    ),
    _herramienta(
        "ver_prevision",
        "Previsión diaria de una estación: temperaturas, lluvia y evapotranspiración.",
        {"codigo": {"type": "string", "description": "Código de la estación, como CI22"}},
    ),
    _herramienta(
        "ver_lecturas",
        "Últimos datos observados (no previstos) de una estación.",
        {
            "codigo": {"type": "string"},
            "dias": {"type": "integer", "description": f"De 1 a {MAX_DIAS_LECTURAS}"},
        },
    ),
]


def _umbrales(usuario: UsuarioDB) -> tuple[float, float]:
    helada = UMBRAL_HELADA if usuario.umbral_helada is None else usuario.umbral_helada
    calor = UMBRAL_CALOR if usuario.umbral_calor is None else usuario.umbral_calor
    return helada, calor


def _favoritas(db: Session, usuario: UsuarioDB) -> list[str]:
    consulta = select(FavoritaDB.estacion_codigo).where(FavoritaDB.usuario_id == usuario.id)
    return list(db.scalars(consulta.order_by(FavoritaDB.estacion_codigo)))


def _sin_tildes(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def ejecutar(
    nombre: str, datos: dict[str, Any], db: Session, usuario: UsuarioDB, dia: date
) -> str:
    """Resultado de una herramienta en JSON. Lanza ValueError si los datos no valen."""
    helada, calor = _umbrales(usuario)
    if nombre == "buscar_riesgos":
        tipo = TipoRiesgo(datos["tipo"])
        es_helada = tipo is TipoRiesgo.helada
        umbral = datos.get("umbral")
        if umbral is None:
            umbral = helada if es_helada else calor
        minimo, maximo = (-20, 15) if es_helada else (20, 55)
        if not minimo <= umbral <= maximo:
            raise ValueError(f"El umbral debe estar entre {minimo} y {maximo}")
        codigos = _favoritas(db, usuario) if datos.get("solo_favoritas", False) else None
        riesgos = buscar_riesgos(
            db, tipo, umbral, dia, DIAS, codigos, datos.get("provincia")
        ).model_dump(mode="json")
        total = len(riesgos["estaciones"])
        riesgos["estaciones"] = riesgos["estaciones"][:MAX_ESTACIONES]
        return json.dumps({**riesgos, "total_estaciones": total}, ensure_ascii=False)

    if nombre == "buscar_estaciones":
        buscado = _sin_tildes(datos.get("texto", "").strip())
        estaciones = db.scalars(select(EstacionDB).order_by(EstacionDB.codigo))
        return json.dumps(
            [
                EstacionOut.model_validate(e).model_dump()
                for e in estaciones
                if buscado
                in _sin_tildes(f"{e.codigo} {e.provincia} {e.municipio} {e.paraje}")
            ][:MAX_ESTACIONES],
            ensure_ascii=False,
        )

    if nombre in ("ver_prevision", "ver_lecturas"):
        try:
            estacion = buscar_estacion(datos["codigo"], db)
        except HTTPException:
            raise ValueError("No existe ninguna estación con ese código") from None
        if nombre == "ver_prevision":
            return ver_prevision(estacion, db, dia, helada, calor).model_dump_json()
        dias = max(1, min(datos.get("dias", 7), MAX_DIAS_LECTURAS))
        lecturas = listar_lecturas(estacion, db, None, None, dias)
        return json.dumps(
            [LecturaOut.model_validate(x).model_dump(mode="json") for x in lecturas]
        )

    raise ValueError(f"Herramienta desconocida: {nombre}")


def _instrucciones(db: Session, usuario: UsuarioDB, dia: date) -> str:
    helada, calor = _umbrales(usuario)
    favoritas = ", ".join(_favoritas(db, usuario)) or "ninguna"
    # No se envía el correo ni ningún otro dato personal.
    return (
        "Eres el asistente de AgroAlerta España, una aplicación de datos agroclimáticos "
        "de España. Responde en español, de forma breve y en texto sin formato "
        "Markdown.\n"
        "Usa las herramientas para obtener los datos y no inventes cifras. Si los datos "
        "no bastan para contestar, dilo. Distingue lo observado de lo previsto. Los "
        "avisos son orientativos y no son consejo agronómico.\n"
        f"Hoy es {dia.isoformat()} en España.\n"
        f"Estaciones favoritas de la persona: {favoritas}.\n"
        f"Sus umbrales: helada {helada} °C o menos; calor {calor} °C o más."
    )


def _crear(cliente: Any, modelo: str, **peticion: Any) -> Any:
    peticion.update(
        model=modelo, max_tokens=MAX_TOKENS, output_config={"effort": "medium"}
    )
    if modelo in CON_RELEVO:
        return cliente.beta.messages.create(
            betas=["server-side-fallback-2026-07-01"], fallbacks="default", **peticion
        )
    return cliente.messages.create(**peticion)


def preguntar(
    cliente: Any, modelo: str, pregunta: str, db: Session, usuario: UsuarioDB, dia: date
) -> Respuesta:
    instrucciones = _instrucciones(db, usuario, dia)
    mensajes: list[dict[str, Any]] = [{"role": "user", "content": pregunta}]
    entrada = salida = 0
    limite = monotonic() + PLAZO

    for _ in range(MAX_VUELTAS):
        if monotonic() > limite:
            raise ErrorAsistente("La respuesta estaba tardando demasiado")
        # Libera la conexión a la base de datos mientras responde el modelo.
        db.commit()
        respuesta = _crear(
            cliente,
            modelo,
            system=instrucciones,
            tools=HERRAMIENTAS,
            messages=list(mensajes),
        )
        entrada += respuesta.usage.input_tokens
        salida += respuesta.usage.output_tokens

        if respuesta.stop_reason == "refusal":
            raise ErrorAsistente("El modelo no ha querido responder a esa pregunta")
        if respuesta.stop_reason == "max_tokens":
            raise ErrorAsistente("La respuesta era demasiado larga. Concreta la pregunta")

        if respuesta.stop_reason != "tool_use":
            texto = "".join(b.text for b in respuesta.content if b.type == "text").strip()
            if not texto:
                raise ErrorAsistente("El modelo no ha devuelto ninguna respuesta")
            return Respuesta(texto, entrada, salida)

        resultados = []
        for bloque in respuesta.content:
            if bloque.type != "tool_use":
                continue
            resultado = {"type": "tool_result", "tool_use_id": bloque.id}
            try:
                resultado["content"] = ejecutar(bloque.name, bloque.input, db, usuario, dia)
            except (KeyError, TypeError, ValueError) as error:
                resultado.update(content=f"Error: {error}", is_error=True)
            resultados.append(resultado)
        # El contenido del modelo se devuelve tal cual, incluido el razonamiento.
        mensajes.append({"role": "assistant", "content": respuesta.content})
        mensajes.append({"role": "user", "content": resultados})

    raise ErrorAsistente("La pregunta necesitaba demasiadas consultas. Concrétala")


def _sin_nulos(esquema: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Algunos proveedores no admiten "este tipo o null": se vuelve un campo opcional."""
    opciones = esquema.get("anyOf")
    if not opciones:
        return esquema, False
    [tipo] = [o for o in opciones if o.get("type") != "null"]
    resto = {k: v for k, v in esquema.items() if k != "anyOf"}
    return {**tipo, **resto}, True


def herramientas_compatibles() -> list[dict[str, Any]]:
    """Las mismas herramientas, en el formato de OpenAI."""
    resultado = []
    for herramienta in HERRAMIENTAS:
        propiedades, obligatorias = {}, []
        for nombre, esquema in herramienta["input_schema"]["properties"].items():
            propiedades[nombre], opcional = _sin_nulos(esquema)
            if not opcional:
                obligatorias.append(nombre)
        parametros = {"type": "object", "properties": propiedades, "required": obligatorias}
        resultado.append(
            {
                "type": "function",
                "function": {
                    "name": herramienta["name"],
                    "description": herramienta["description"],
                    "parameters": parametros,
                },
            }
        )
    return resultado


def preguntar_compatible(
    cliente: Any, modelo: str, pregunta: str, db: Session, usuario: UsuarioDB, dia: date
) -> Respuesta:
    """Como `preguntar`, para los proveedores con el formato de OpenAI."""
    mensajes: list[dict[str, Any]] = [
        {"role": "system", "content": _instrucciones(db, usuario, dia)},
        {"role": "user", "content": pregunta},
    ]
    herramientas = herramientas_compatibles()
    entrada = salida = 0
    limite = monotonic() + PLAZO

    for _ in range(MAX_VUELTAS):
        if monotonic() > limite:
            raise ErrorAsistente("La respuesta estaba tardando demasiado")
        db.commit()
        respuesta = cliente.chat(modelo, list(mensajes), herramientas, MAX_TOKENS)
        consumo = respuesta.get("usage") or {}
        entrada += consumo.get("prompt_tokens") or 0
        salida += consumo.get("completion_tokens") or 0

        try:
            opcion = respuesta["choices"][0]
            mensaje = opcion["message"]
            motivo = opcion.get("finish_reason")
            llamadas = mensaje.get("tool_calls") or []
        except (KeyError, IndexError, TypeError, AttributeError):
            raise ErrorAsistente("El modelo no ha devuelto ninguna respuesta") from None

        if motivo == "content_filter":
            raise ErrorAsistente("El modelo no ha querido responder a esa pregunta")
        if motivo == "length":
            raise ErrorAsistente("La respuesta era demasiado larga. Concreta la pregunta")

        if not llamadas:
            texto = mensaje.get("content")
            if not isinstance(texto, str) or not texto.strip():
                raise ErrorAsistente("El modelo no ha devuelto ninguna respuesta")
            return Respuesta(texto.strip(), entrada, salida)

        # El mensaje se devuelve tal cual: algunos proveedores añaden datos que esperan de vuelta.
        mensajes.append(mensaje)
        for llamada in llamadas:
            try:
                funcion = llamada["function"]
                datos = json.loads(funcion.get("arguments") or "{}")
                if not isinstance(datos, dict):
                    raise ValueError("Los argumentos no son un objeto")
                contenido = ejecutar(funcion["name"], datos, db, usuario, dia)
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                contenido = f"Error: {error}"
            mensajes.append(
                {"role": "tool", "tool_call_id": llamada.get("id"), "content": contenido}
            )

    raise ErrorAsistente("La pregunta necesitaba demasiadas consultas. Concrétala")
