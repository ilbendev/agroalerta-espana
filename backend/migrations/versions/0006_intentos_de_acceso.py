"""Contador de intentos de inicio de sesión."""

from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "intentos_acceso",
        sa.Column("clave", sa.String(64), primary_key=True),
        sa.Column("intentos", sa.Integer, nullable=False),
        sa.Column("desde", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("intentos_acceso")
