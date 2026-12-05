from fastapi import FastAPI

app = FastAPI(title="AgroAlerta Murcia", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Permite comprobar que el servicio está arrancado."""
    return {"status": "ok"}
