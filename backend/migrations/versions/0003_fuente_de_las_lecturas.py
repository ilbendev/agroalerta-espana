"""Origen de cada lectura."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Lo que ya había cargado viene del histórico de la CARM.
    op.add_column(
        "lecturas_diarias",
        sa.Column("fuente", sa.String(10), nullable=False, server_default="carm"),
    )


def downgrade() -> None:
    op.drop_column("lecturas_diarias", "fuente")
