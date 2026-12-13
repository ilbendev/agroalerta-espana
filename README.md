# AgroAlerta España

Aplicación web para consultar datos agroclimáticos de toda España y recibir alertas de
heladas y calor. Cubre las 52 provincias con unas 540 estaciones, con selector por provincia.

> **In English:** a web app for agroclimatic data and frost/heat alerts across Spain (about 540 stations in all 52 provinces). FastAPI and PostgreSQL backend, React and TypeScript frontend, user accounts, Telegram alerts and an optional AI assistant that works with eight AI providers. Runs with Docker, tested in CI and deployed on Azure with HTTPS.

**Prueba la web:** https://agroalerta-murcia.spaincentral.cloudapp.azure.com

Está en una máquina pequeña de Azure con crédito de estudiante, así que puede no estar
siempre disponible. El asistente con IA pide la clave de cada persona (de varios proveedores); la web no gasta
ninguna del autor.

Cada cambio pasa por integración continua (GitHub Actions): tests con PostgreSQL,
comprobación de migraciones, análisis, tests y compilación del frontend, y construcción de
las imágenes Docker.

## Capturas

Tomadas en local el 13 de diciembre de 2026.

![Portada con las cifras de toda España](docs/capturas/portada.png)

![Mapa de estaciones y avisos de heladas y calor](docs/capturas/mapa.png)

![Previsión y datos observados de una estación](docs/capturas/graficas.png)

![Estaciones favoritas, umbrales propios y conexión con Telegram](docs/capturas/cuenta.png)

![Asistente con IA, que funciona con la clave de cada persona](docs/capturas/asistente.png)

![Página para crear la cuenta](docs/capturas/registro.png)

## Fuentes de datos

| Fuente | Uso | Estado |
| --- | --- | --- |
| [Datos abiertos de la Región de Murcia](https://datosabiertos.regiondemurcia.es/) (IMIDA) | Estaciones de Murcia e histórico diario 2018-2020 | Implementado |
| [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, uso no comercial) | Previsión para las alertas, en toda España | Implementado |
| [SiAR](https://www.siar.es/) (Ministerio de Agricultura) | Estaciones de toda España y datos observados recientes | Implementado (los datos necesitan token) |

SiAR no tiene estaciones en Cataluña, País Vasco, Cantabria, Asturias, La Rioja, Ourense,
Pontevedra, Ceuta ni Melilla. En esas provincias hay un punto en la capital **solo con
previsión**, y la web lo indica.

Las alertas se basan en previsiones, no en mediciones.

### SiAR (opcional)

Hay que darse de alta en la API desde [SiAR](https://www.siar.es/) y poner el token en
`SIAR_TOKEN`, en `.env`. Sin token, el resto de la aplicación funciona igual.

```powershell
docker compose exec api python -m scripts.actualizar_siar
```

SiAR limita las descargas a 100 registros por minuto y 10.000 al día. Con unas 500
estaciones, la primera carga (7 días) tarda algo más de media hora, y cada actualización
diaria unos 10 minutos. Además, falla si se piden muchas estaciones a la vez, así que se
piden de 40 en 40. Cada lectura indica su origen en los campos `fuente` y `credito`.
Fuente de esos datos: SiAR, Ministerio de Agricultura, Pesca y Alimentación.

Fuera de Murcia se usan los códigos de SiAR con el prefijo `S-`. En Murcia los códigos son
distintos; la equivalencia está en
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
| `GET /riesgos?tipo=helada&dias=7&provincia=Teruel` | Estaciones con riesgo (`helada` o `calor`); la provincia es opcional |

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
- Inicio de sesión: tras 5 intentos fallidos de una cuenta desde una IP, o 20 desde una IP
  con cualquier correo, se responde `429` durante un máximo de 15 minutos, con la cabecera
  `Retry-After`. Se comprueba antes de mirar la contraseña y funciona igual si el correo no
  existe.
- El límite va unido a la IP para que nadie pueda bloquear la cuenta de otra persona desde
  fuera. A cambio, no frena un ataque repartido entre muchas IP contra una sola cuenta.
- La API solo acepta la IP del cliente que le envía el proxy de la web (`172.30.57.10`).
  En local, Docker puede mostrar la misma IP para todas las conexiones.
- La tabla guarda un HMAC de la IP y del correo, no sus valores.
- El registro no tiene límite todavía.
- Si ya tenías los contenedores de una versión anterior, la red ha cambiado: arranca una vez
  con `docker compose up -d --build --force-recreate`. Los datos se conservan.

## Asistente con IA

En la web, con la sesión iniciada, se puede preguntar en lenguaje normal («¿habrá heladas en
Cieza esta semana?»). El modelo no responde de memoria: pide los datos mediante herramientas
que consultan la base de datos (riesgos, estaciones, previsión y lecturas).

Cada persona elige **el proveedor y usa su propia clave**: Anthropic, OpenAI, Google Gemini,
Mistral, Groq, OpenRouter, DeepSeek o xAI. El coste, si lo hay, se cobra en su cuenta. El
proyecto no incluye ninguna clave.

| Método y ruta | Qué hace |
| --- | --- |
| `POST /asistente` | Responde a `pregunta` con el `proveedor` y `modelo` elegidos. Necesita sesión y la cabecera `X-Clave-IA` |
| `POST /asistente/modelos` | Modelos que ofrece el `proveedor` a esa clave |

Decisiones y límites:

- Anthropic se usa con su biblioteca oficial. Los demás comparten el formato de la API de
  OpenAI, así que un solo conector sirve para todos (`backend/app/proveedores.py`).
- Las direcciones de los proveedores son fijas: no se puede escribir una propia, para que el
  servidor no pueda usarse para llamar a su red interna (SSRF). Tampoco se siguen
  redirecciones.
- La clave no se guarda ni se registra: pasa por el servidor solo durante la petición. En la
  web vive en memoria y se borra al recargar, al cerrar sesión o al cambiar de proveedor.
- Un despliegue público necesita HTTPS, porque la clave viaja en cada pregunta.
- El servidor nunca usa una clave propia: sin la cabecera, la petición se rechaza.
- Las herramientas solo leen, así que una pregunta maliciosa no puede cambiar datos.
- Al proveedor se envían la pregunta, los datos de las estaciones, las favoritas y los
  umbrales; no el correo.
- Cada pregunta es independiente, con un máximo de 500 caracteres y 5 llamadas al modelo.
- Fuera de Anthropic hay que elegir un modelo que admita herramientas (*tool calling*).
- Con Claude Opus y Sonnet, si el modelo rechaza una petición por seguridad, la API puede
  reintentarla con otro modelo, que se cobra a su precio.
- Los tests simulan las respuestas. **No se ha probado una respuesta real** de ningún
  proveedor, solo el rechazo de una clave falsa.
- No hay límite de preguntas por usuario.

## Riesgos

Por defecto se avisa de helada con mínimas de 2 °C o menos y de calor con máximas de
38 °C o más. Se pueden cambiar en cada consulta. Son valores orientativos, no consejo
agronómico. La previsión es la temperatura del aire a 2 m calculada por un modelo: en
fondos de valle la helada a ras de suelo puede ser más intensa.

Previsión: [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

## Actualización automática

El servicio `planificador` mantiene los datos al día (hora de Madrid):

| Hora | Tarea |
| --- | --- |
| 07:00, 13:00 y 19:00 | Previsión de Open-Meteo y envío de alertas |
| 09:30 | Datos observados de SiAR, si hay token |

Al arrancar, si la previsión tiene más de 6 horas o faltan datos de SiAR, los descarga sin
esperar. Solo funciona mientras Docker esté encendido.

## Avisos por Telegram

<img src="docs/capturas/telegram.jpg" alt="Chat con el bot: conexión y aviso de helada con las temperaturas previstas" width="320">

Prueba real del bot el 13 de diciembre de 2026: conexión y aviso de helada.

1. En Telegram, habla con [@BotFather](https://t.me/BotFather), envía `/newbot` y sigue los
   pasos.
2. Pon en `.env` el token en `TELEGRAM_BOT_TOKEN` y el nombre de usuario del bot, sin la @,
   en `TELEGRAM_BOT_USERNAME`. El token da control del bot: no lo compartas.
3. `docker compose up -d --build`.
4. En la web, entra en tu cuenta, pulsa **Conectar Telegram**, abre el enlace y pulsa
   **Iniciar**.

Para no esperar a la siguiente hora:

```powershell
docker compose exec planificador python -m scripts.enviar_alertas
```

Decisiones y límites:

- El enlace de conexión lleva un código aleatorio de un solo uso que caduca en 15 minutos.
- Cada riesgo (usuario, estación, día y tipo) se avisa una vez; no hay recordatorios.
- Solo se aceptan conversaciones privadas con el bot. `/stop` desconecta.
- El bot usa *long polling*, así que no hace falta exponer el servidor a internet. Solo
  puede haber una copia escuchando con el mismo token.

## Frontend

React y TypeScript con Vite. Muestra un mapa de las estaciones con su riesgo, un selector de
provincia, los avisos de los próximos días y, por estación, la previsión y los datos observados en gráficas y tabla.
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

## Publicar en un servidor

`docker-compose.prod.yml` añade HTTPS con Caddy y deja a la vista solo los puertos de la web.
Pasos en [docs/despliegue.md](docs/despliegue.md).

## Tests

Los del backend usan el PostgreSQL de Docker, en una base de datos aparte.

```powershell
docker compose up -d db
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

## Autor

**Ilyas Benbraitit Karim**, estudiante de Desarrollo de Aplicaciones Web (2º DAW). Busco empresa para hacer las prácticas.

- GitHub: [@Ilyas212121](https://github.com/Ilyas212121)

Proyecto desarrollado con ayuda de herramientas de inteligencia artificial.
