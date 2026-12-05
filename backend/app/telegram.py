"""Cliente mínimo de la API de bots de Telegram.

El token va en la ruta de la URL, así que la URL nunca se imprime ni aparece en errores.
"""

import json
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen

URL = "https://api.telegram.org"


class TelegramError(Exception):
    def __init__(self, mensaje: str, estado: int | None = None) -> None:
        super().__init__(mensaje)
        self.estado = estado


class Telegram:
    def __init__(self, token: str) -> None:
        self._token = token

    def _llamar(self, metodo: str, datos: dict, espera: float = 20) -> object:
        peticion = Request(
            f"{URL}/bot{self._token}/{metodo}",
            data=json.dumps(datos).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(peticion, timeout=espera) as respuesta:
                return json.load(respuesta)["result"]
        except HTTPError as error:
            raise TelegramError(f"Telegram respondió {error.code}", error.code) from None
        # OSError cubre también los cortes de conexión mientras se lee la respuesta.
        except (OSError, HTTPException, ValueError, KeyError):
            raise TelegramError("No se pudo hablar con Telegram") from None

    def enviar(self, chat_id: int, texto: str) -> None:
        # Texto plano: no hay que escapar nada.
        self._llamar("sendMessage", {"chat_id": chat_id, "text": texto})

    def novedades(self, desde: int, segundos: int = 25) -> list[dict]:
        """Espera mensajes nuevos (long polling)."""
        datos = {"offset": desde, "timeout": segundos, "allowed_updates": ["message"]}
        return self._llamar("getUpdates", datos, espera=segundos + 10)
