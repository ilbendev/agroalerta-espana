"""Los tests de base de datos usan un PostgreSQL real, en una base aparte.

Antes de lanzarlos:  docker compose up -d db
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.main import app


@pytest.fixture(scope="session")
def engine():
    nombre = f"{settings.postgres_db}_test"
    admin = create_engine(settings.database_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as con:
        # Se crea de cero en cada ejecución: así no arrastra tablas de otra rama.
        con.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        con.execute(text(f'CREATE DATABASE "{nombre}"'))
    admin.dispose()

    url = settings.database_url.set(database=nombre)
    # Las tablas se crean con las migraciones, así también quedan probadas.
    alembic = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    alembic.set_main_option("sqlalchemy.url", url.render_as_string(hide_password=False))
    command.upgrade(alembic, "head")

    motor = create_engine(url)
    yield motor
    motor.dispose()


@pytest.fixture
def db(engine):
    """Cada test trabaja dentro de una transacción que se deshace al acabar."""
    with engine.connect() as conexion:
        transaccion = conexion.begin()
        with Session(bind=conexion, join_transaction_mode="create_savepoint") as session:
            yield session
        transaccion.rollback()


@pytest.fixture
def cliente(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
