"""Proveedores de IA que usan el formato de la API de OpenAI (chat con herramientas).

Las direcciones son fijas a propósito: si la persona pudiera escribir una, el servidor
haría peticiones a donde quisiera (SSRF), incluida su red interna.
"""

from dataclasses import dataclass
from typing import Any

import httpx2


@dataclass(frozen=True)
class Proveedor:
    nombre: str
    url: str
    # OpenAI cambió el nombre del parámetro que limita la respuesta.
    campo_tope: str = "max_tokens"


COMPATIBLES = {
    "openai": Proveedor("OpenAI", "https://api.openai.com/v1", "max_completion_tokens"),
    "google": Proveedor("Google", "https://generativelanguage.googleapis.com/v1beta/openai"),
    "mistral": Proveedor("Mistral", "https://api.mistral.ai/v1"),
    "groq": Proveedor("Groq", "https://api.groq.com/openai/v1"),
    "openrouter": Proveedor("OpenRouter", "https://openrouter.ai/api/v1"),
    "deepseek": Proveedor("DeepSeek", "https://api.deepseek.com/v1"),
    "xai": Proveedor("xAI", "https://api.x.ai/v1"),
}


class ErrorProveedor(Exception):
    """Lleva un mensaje que se puede enseñar: nunca incluye la clave."""

    def __init__(self, estado: int, mensaje: str) -> None:
        super().__init__(mensaje)
        self.estado = estado
        self.mensaje = mensaje


class ClienteCompatible:
    def __init__(
        self, proveedor: Proveedor, clave: str, http: httpx2.Client | None = None
    ) -> None:
        self.proveedor = proveedor
        self._cabeceras = {"Authorization": f"Bearer {clave}"}
        # Sin seguir redirecciones: la clave no puede acabar en otro sitio.
        self._http = http or httpx2.Client(timeout=50)

    def _pedir(self, metodo: str, ruta: str, **opciones: Any) -> dict[str, Any]:
        nombre = self.proveedor.nombre
        try:
            respuesta = self._http.request(
                metodo, f"{self.proveedor.url}{ruta}", headers=self._cabeceras, **opciones
            )
        except httpx2.TimeoutException:
            raise ErrorProveedor(504, f"{nombre} ha tardado demasiado en responder") from None
        except httpx2.HTTPError:
            raise ErrorProveedor(502, f"No se pudo conectar con {nombre}") from None

        estado = respuesta.status_code
        # Nunca se responde 401: la web lo entendería como sesión caducada.
        if estado in (401, 403):
            raise ErrorProveedor(400, f"La clave de {nombre} no es válida o no tiene permiso")
        if estado == 402:
            raise ErrorProveedor(400, f"Tu cuenta de {nombre} no tiene saldo suficiente")
        if estado == 404:
            raise ErrorProveedor(400, f"{nombre} no tiene ese modelo")
        if estado == 429:
            raise ErrorProveedor(429, f"Tu cuenta de {nombre} ha llegado a su límite")
        if estado in (400, 422):
            raise ErrorProveedor(
                400, f"{nombre} ha rechazado la petición. Comprueba la clave y el modelo"
            )
        if estado != 200:
            raise ErrorProveedor(502, f"{nombre} ha respondido con un error")
        try:
            datos = respuesta.json()
        except ValueError:
            raise ErrorProveedor(502, f"{nombre} ha respondido algo que no se entiende") from None
        if not isinstance(datos, dict):
            raise ErrorProveedor(502, f"{nombre} ha respondido algo que no se entiende")
        return datos

    def chat(
        self, modelo: str, mensajes: list[dict], herramientas: list[dict], tope: int
    ) -> dict[str, Any]:
        cuerpo = {
            "model": modelo,
            "messages": mensajes,
            "tools": herramientas,
            self.proveedor.campo_tope: tope,
        }
        return self._pedir("POST", "/chat/completions", json=cuerpo)

    def modelos(self) -> list[str]:
        filas = self._pedir("GET", "/models").get("data") or []
        # Google antepone "models/" al identificador.
        nombres = (str(f.get("id", "")).removeprefix("models/") for f in filas)
        return sorted({n for n in nombres if n})

    def close(self) -> None:
        self._http.close()
