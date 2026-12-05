from fastapi import FastAPI

from .rutas import router as estaciones
from .rutas_auth import router as auth
from .rutas_prevision import router as prevision
from .rutas_telegram import router as telegram
from .rutas_usuarios import router as usuarios

app = FastAPI(title="AgroAlerta Murcia", version="0.6.0")
app.include_router(estaciones)
app.include_router(prevision)
app.include_router(auth)
app.include_router(usuarios)
app.include_router(telegram)


@app.get("/health")
def health() -> dict[str, str]:
    """Permite comprobar que el servicio está arrancado."""
    return {"status": "ok"}
