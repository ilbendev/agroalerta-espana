"""Provincia de cada estación, para cubrir toda España."""

from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Las estaciones que ya había son todas de Murcia.
    op.add_column(
        "estaciones",
        sa.Column("provincia", sa.String(50), nullable=False, server_default="Murcia"),
    )
    op.create_index("ix_estaciones_provincia", "estaciones", ["provincia"])


def downgrade() -> None:
    op.drop_index("ix_estaciones_provincia", "estaciones")
    op.drop_column("estaciones", "provincia")
