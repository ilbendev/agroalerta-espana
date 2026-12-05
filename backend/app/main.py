from fastapi import FastAPI

from .rutas import router as estaciones
from .rutas_prevision import router as prevision

app = FastAPI(title="AgroAlerta Murcia", version="0.3.0")
app.include_router(estaciones)
app.include_router(prevision)


@app.get("/health")
def health() -> dict[str, str]:
    """Permite comprobar que el servicio está arrancado."""
    return {"status": "ok"}
