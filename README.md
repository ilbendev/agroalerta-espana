# AgroAlerta Murcia

Aplicación web para consultar datos agroclimáticos de la Región de Murcia y recibir
alertas de heladas y calor. En desarrollo.

## Fuentes de datos

| Fuente | Uso | Estado |
| --- | --- | --- |
| [Datos abiertos de la Región de Murcia](https://datosabiertos.regiondemurcia.es/) (IMIDA) | Histórico diario 2018-2020 y estaciones | Implementado |
| [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, uso no comercial) | Previsión para las alertas | Pendiente |
| [SiAR](https://www.siar.es/) (Ministerio de Agricultura) | Datos observados recientes | Pendiente |

Mientras no esté conectado SiAR, las alertas se basan en previsiones, no en mediciones.

El histórico incluye lecturas de una estación (JU62) que no aparece en la lista oficial.
Esas lecturas se descartan al cargar.

## Arrancar con Docker (PowerShell)

```powershell
Copy-Item .env.example .env   # y cambia la contraseña
docker compose up -d --build
docker compose exec api python -m scripts.cargar_historico
```

La documentación de la API queda en http://127.0.0.1:8080/docs

| Método y ruta | Qué devuelve |
| --- | --- |
| `GET /estaciones` | Todas las estaciones |
| `GET /estaciones/{codigo}` | Una estación |
| `GET /estaciones/{codigo}/lecturas?desde=&hasta=&limite=` | Sus lecturas diarias |

## Tests

Usan el PostgreSQL de Docker, en una base de datos aparte.

```powershell
docker compose up -d db
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```
