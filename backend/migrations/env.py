from alembic import context
from sqlalchemy import create_engine

from app.config import settings
from app.orm import Base

# Los tests pasan su propia URL; si no, se usa la de la configuración.
url = context.config.get_main_option("sqlalchemy.url") or settings.database_url

with create_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
