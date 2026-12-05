from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app import telegram, vinculos
from app.alertas import enviar_alertas, trocear
from app.carga import guardar_estaciones, guardar_previsiones
from app.config import settings
from app.fechas import hoy
from app.mensajes_bot import atender
from app.orm import FavoritaDB, UsuarioDB
from app.sources.modelos import Estacion, PrevisionDiaria
from app.telegram import Telegram, TelegramError


class TelegramFalso:
    def __init__(self, error: TelegramError | None = None) -> None:
        self.error = error
        self.enviados: list[tuple[int, str]] = []

    def enviar(self, chat_id: int, texto: str) -> None:
        if self.error:
            raise self.error
        self.enviados.append((chat_id, texto))


def crear_usuario(db, email="ana@agroalerta.es", chat=None, helada=None) -> UsuarioDB:
    usuario = UsuarioDB(email=email, hash="x", telegram_chat_id=chat, umbral_helada=helada)
    db.add(usuario)
    db.commit()
    db.add(FavoritaDB(usuario_id=usuario.id, estacion_codigo="ZZ01"))
    db.commit()
    return usuario


@pytest.fixture
def prevision(db):
    guardar_estaciones(db, [Estacion("ZZ01", "SIAM", "Uno", "Murcia", 37.9, -1.1, 40)])
    guardar_previsiones(db, [PrevisionDiaria("ZZ01", hoy(), 3.0, 15.0, 0.0, 1.0)])
    db.commit()


def test_cada_riesgo_se_avisa_una_sola_vez_con_el_umbral_de_cada_uno(db, prevision):
    # Mínima de 3 °C: es riesgo con umbral 4, no con el de por defecto (2).
    crear_usuario(db, "ana@agroalerta.es", chat=5_000_000_001, helada=4)
    crear_usuario(db, "luis@agroalerta.es", chat=222)
    crear_usuario(db, "sin-chat@agroalerta.es", helada=4)
    telegram = TelegramFalso()

    assert enviar_alertas(db, telegram, hoy()) == 1
    assert enviar_alertas(db, telegram, hoy()) == 0

    chat, texto = telegram.enviados[0]
    assert chat == 5_000_000_001
    assert "Uno (Murcia)" in texto and "3,0 °C" in texto and "Open-Meteo" in texto


def test_si_falla_el_envio_se_reintenta(db, prevision):
    crear_usuario(db, chat=111, helada=4)

    assert enviar_alertas(db, TelegramFalso(TelegramError("caído", 502)), hoy()) == 0
    assert enviar_alertas(db, TelegramFalso(), hoy()) == 1


def test_si_bloquean_el_bot_se_desconecta(db, prevision):
    usuario = crear_usuario(db, chat=111, helada=4)

    enviar_alertas(db, TelegramFalso(TelegramError("bloqueado", 403)), hoy())

    assert db.scalar(select(UsuarioDB.telegram_chat_id).where(UsuarioDB.id == usuario.id)) is None


def test_un_corte_de_conexion_es_un_error_de_telegram(monkeypatch):
    def cortada(*_args, **_kwargs):
        raise ConnectionResetError

    monkeypatch.setattr(telegram, "urlopen", cortada)

    with pytest.raises(TelegramError):
        Telegram("token-de-prueba").novedades(0)


def test_los_mensajes_largos_se_parten():
    mensajes = trocear(["x" * 1500] * 4)

    assert len(mensajes) == 2
    assert all(len(m) <= 4096 for m in mensajes)


def mensaje(texto: str, chat: int = 111, tipo: str = "private") -> dict:
    return {"update_id": 1, "message": {"text": texto, "chat": {"id": chat, "type": tipo}}}


def test_el_codigo_vale_una_vez_y_caduca(db, prevision):
    usuario = crear_usuario(db)
    ahora = datetime.now(UTC)
    codigo = vinculos.crear_codigo(db, usuario, ahora)

    tarde = ahora + timedelta(minutes=16)
    assert "caducado" in atender(db, mensaje(f"/start {codigo}"), tarde)[1]
    assert "Conectado" in atender(db, mensaje(f"/start {codigo}"), ahora)[1]
    assert "ya está conectado" in atender(db, mensaje(f"/start {codigo}"), ahora)[1]
    assert "caducado" in atender(db, mensaje(f"/start {codigo}", chat=999), ahora)[1]
    assert usuario.telegram_chat_id == 111

    assert "No recibirás" in atender(db, mensaje("/stop"), ahora)[1]
    db.refresh(usuario)
    assert usuario.telegram_chat_id is None


def test_el_bot_ignora_los_grupos(db):
    assert atender(db, mensaje("/start abc", tipo="group"), datetime.now(UTC)) is None


def sesion(cliente) -> dict:
    datos = {"email": "ana@agroalerta.es", "contrasena": "una-clave-de-prueba"}
    cliente.post("/auth/registro", json=datos)
    token = cliente.post(
        "/auth/login", data={"username": datos["email"], "password": datos["contrasena"]}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_enlace_de_telegram(cliente, monkeypatch):
    assert cliente.post("/usuarios/me/telegram").status_code == 401
    auth = sesion(cliente)

    monkeypatch.setattr(settings, "telegram_bot_username", None)
    assert cliente.post("/usuarios/me/telegram", headers=auth).status_code == 503

    monkeypatch.setattr(settings, "telegram_bot_username", "bot_de_prueba")
    enlace = cliente.post("/usuarios/me/telegram", headers=auth).json()["enlace"]
    perfil = cliente.get("/usuarios/me", headers=auth).json()

    assert enlace.startswith("https://t.me/bot_de_prueba?start=")
    assert perfil["telegram_vinculado"] is False
    assert "telegram_chat_id" not in perfil and "telegram_codigo" not in perfil
    assert cliente.delete("/usuarios/me/telegram", headers=auth).status_code == 204
