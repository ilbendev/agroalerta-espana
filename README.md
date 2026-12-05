# AgroAlerta Murcia

Aplicación web para consultar datos agroclimáticos de la Región de Murcia y recibir
alertas de heladas y calor. En desarrollo.

Cada cambio pasa por integración continua (GitHub Actions): tests con PostgreSQL,
comprobación de migraciones, análisis, tests y compilación del frontend, y construcción de
las imágenes Docker.

## Fuentes de datos

| Fuente | Uso | Estado |
| --- | --- | --- |
| [Datos abiertos de la Región de Murcia](https://datosabiertos.regiondemurcia.es/) (IMIDA) | Histórico diario 2018-2020 y estaciones | Implementado |
| [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, uso no comercial) | Previsión para las alertas | Implementado |
| [SiAR](https://www.siar.es/) (Ministerio de Agricultura) | Datos observados recientes de 32 estaciones | Implementado (necesita token) |

Las alertas se basan en previsiones, no en mediciones.

### SiAR (opcional)

Hay que darse de alta en la API desde [SiAR](https://www.siar.es/) y poner el token en
`SIAR_TOKEN`, en `.env`. Sin token, el resto de la aplicación funciona igual.

```powershell
docker compose exec api python -m scripts.actualizar_siar
```

SiAR limita las descargas a 100 registros por minuto, así que la primera carga (30 días)
tarda unos 10 minutos. También admite 10.000 registros al día, por eso `--dias` llega
como máximo a 280. Cada lectura indica su origen en los campos `fuente` y `credito`.
Fuente de esos datos: SiAR, Ministerio de Agricultura, Pesca y Alimentación.

SiAR usa otros códigos de estación; la equivalencia está en
`backend/app/sources/siar.py`. Entre 2021 y el inicio de la primera descarga no hay datos.

El histórico incluye lecturas de una estación (JU62) que no aparece en la lista oficial.
Esas lecturas se descartan al cargar.

## Arrancar con Docker (PowerShell)

```powershell
Copy-Item .env.example .env   # cambia la contraseña y rellena JWT_SECRET
docker compose up -d --build
docker compose exec api python -m scripts.cargar_historico
docker compose exec api python -m scripts.actualizar_previsiones
```

La web queda en http://127.0.0.1:8081 y la documentación de la API en
http://127.0.0.1:8080/docs

| Método y ruta | Qué devuelve |
| --- | --- |
| `GET /estaciones` | Todas las estaciones |
| `GET /estaciones/{codigo}` | Una estación |
| `GET /estaciones/{codigo}/lecturas?desde=&hasta=&limite=` | Sus lecturas diarias (sin `desde`, las más recientes) |
| `GET /estaciones/{codigo}/prevision` | Previsión desde hoy, con riesgos |
| `GET /riesgos?tipo=helada&dias=7` | Estaciones con riesgo (`helada` o `calor`) |

## Cuentas

| Método y ruta | Qué hace |
| --- | --- |
| `POST /auth/registro` | Crea una cuenta (`email`, `contrasena` de 8 caracteres o más) |
| `POST /auth/login` | Devuelve el token de sesión |
| `GET /usuarios/me` | Perfil |
| `PUT /usuarios/me/umbrales` | Umbrales propios (el que no se envíe vuelve al valor por defecto) |
| `GET /usuarios/me/favoritas` | Estaciones favoritas |
| `PUT` y `DELETE /usuarios/me/favoritas/{codigo}` | Añade o quita una favorita |
| `GET /usuarios/me/riesgos` | Riesgos de mis favoritas con mis umbrales |

En http://127.0.0.1:8080/docs, el botón **Authorize** permite probar las rutas privadas.

Decisiones y límites conocidos:

- Las contraseñas se guardan como hash Argon2.
- La sesión es un JWT de 60 minutos en la cabecera `Authorization`. No se puede revocar
  antes de que caduque.
- El registro indica si un correo ya existe.
- Falta limitar los intentos de inicio de sesión.

## Riesgos

Por defecto se avisa de helada con mínimas de 2 °C o menos y de calor con máximas de
38 °C o más. Se pueden cambiar en cada consulta. Son valores orientativos, no consejo
agronómico. La previsión es la temperatura del aire a 2 m calculada por un modelo: en
fondos de valle la helada a ras de suelo puede ser más intensa.

Previsión: [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

La actualización se lanza a mano; la programación automática está pendiente.

## Frontend

React y TypeScript con Vite. Muestra un mapa de las estaciones con su riesgo, los avisos de
los próximos días y, por estación, la previsión y los datos observados en gráficas y tabla.
Con una cuenta se pueden guardar estaciones favoritas, fijar umbrales propios y ver solo sus
avisos.

La sesión se guarda en `sessionStorage`: aguanta una recarga y se borra al cerrar la pestaña.
A cambio, un fallo de XSS podría leer el token; por eso no se inserta HTML sin escapar
(React lo escapa por defecto y no se usa `dangerouslySetInnerHTML`).

Para desarrollar, con la API ya arrancada en Docker:

```powershell
cd frontend
npm install
npm run dev
```

Queda en http://localhost:5173. Las peticiones a `/api` se redirigen a la API, tanto en
desarrollo como en Docker, así que no hace falta configurar CORS. `npm test` pasa los tests.

El mapa usa las teselas de [OpenStreetMap](https://www.openstreetmap.org/copyright), válidas
para un proyecto con poco tráfico.

## Tests

Los del backend usan el PostgreSQL de Docker, en una base de datos aparte.

```powershell
docker compose up -d db
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```
