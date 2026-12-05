from fastapi import FastAPI

from .rutas import router as estaciones

app = FastAPI(title="AgroAlerta Murcia", version="0.2.0")
app.include_router(estaciones)


@app.get("/health")
def health() -> dict[str, str]:
    """Permite comprobar que el servicio está arrancado."""
    return {"status": "ok"}
