# AgroAlerta Murcia

Aplicación web para consultar datos agroclimáticos de la Región de Murcia y recibir
alertas de heladas y calor. En desarrollo.

## Fuentes de datos

| Fuente | Uso | Estado |
| --- | --- | --- |
| [Datos abiertos de la Región de Murcia](https://datosabiertos.regiondemurcia.es/) (IMIDA) | Histórico diario 2018-2020 y estaciones | Lectura implementada |
| [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, uso no comercial) | Previsión para las alertas | Pendiente |
| [SiAR](https://www.siar.es/) (Ministerio de Agricultura) | Datos observados recientes | Pendiente |

Mientras no esté conectado SiAR, las alertas se basan en previsiones, no en mediciones.

## Ejecutar en local (PowerShell)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m scripts.descargar_historico
.venv\Scripts\python -m uvicorn app.main:app --reload
```

La documentación de la API queda en http://127.0.0.1:8000/docs
