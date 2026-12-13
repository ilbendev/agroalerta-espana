# Publicar en un servidor

Pasos para una máquina Linux (Ubuntu 24.04) con 1 GB de memoria y un nombre DNS que apunte
a ella. En el cortafuegos solo hacen falta los puertos 80 y 443, y el 22 limitado a quien
administra el servidor, con clave SSH y sin contraseña.

## Preparar la máquina

Con 1 GB, compilar la web puede quedarse sin memoria. Se añaden 2 GB de intercambio:

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

Docker:

```bash
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER   # y volver a entrar
```

## Configurar y arrancar

```bash
git clone https://github.com/Ilyas212121/agroalerta-espana.git
cd agroalerta-espana
cp .env.example .env
chmod 600 .env
nano .env
```

En `.env`, con valores nuevos, distintos de los de desarrollo:

- `POSTGRES_PASSWORD` y `JWT_SECRET`: cada uno el resultado de `openssl rand -hex 32`.
- `DOMINIO`: el nombre del servidor, sin `https://`.
- `SIAR_TOKEN`, `TELEGRAM_BOT_TOKEN` y `TELEGRAM_BOT_USERNAME`: opcionales.
- Añadir `COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml`, para que todas las
  órdenes `docker compose` usen la configuración de producción.

Si se usa el mismo bot de Telegram que en desarrollo, hay que parar antes el de desarrollo
(`docker compose stop bot planificador`): solo puede escuchar uno.

```bash
docker compose up -d --build
docker compose exec api python -m scripts.cargar_historico
docker compose exec api python -m scripts.actualizar_previsiones
docker compose exec api python -m scripts.actualizar_siar   # solo con SIAR_TOKEN
```

## Actualizar

```bash
git pull && docker compose up -d --build
docker compose exec api python -m scripts.cargar_historico   # añade estaciones nuevas
sudo apt-get update && sudo apt-get upgrade
```

## Qué cambia en producción

- Solo Caddy publica puertos. La API y la base de datos no son accesibles desde fuera.
- Caddy consigue y renueva el certificado HTTPS, y redirige HTTP a HTTPS.
- nginx toma la IP del visitante solo de lo que le diga Caddy, así que no se puede falsear
  para saltarse los límites.
- Por IP: unas 5 peticiones de registro y 20 de inicio de sesión por minuto.
- Los servicios vuelven a arrancar si se reinicia el servidor.
- Sin `TELEGRAM_BOT_TOKEN`, el planificador sigue descargando datos, pero el `bot` sale y
  Docker lo vuelve a arrancar una y otra vez: se para con `docker compose stop bot`.

No hay copias de seguridad automáticas de la base de datos.
