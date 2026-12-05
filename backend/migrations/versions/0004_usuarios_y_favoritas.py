"""Usuarios y sus estaciones favoritas."""

from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("hash", sa.String(255), nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("umbral_helada", sa.Float),
        sa.Column("umbral_calor", sa.Float),
    )
    op.create_table(
        "favoritas",
        sa.Column(
            "usuario_id",
            sa.Integer,
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "estacion_codigo",
            sa.String(10),
            sa.ForeignKey("estaciones.codigo"),
            primary_key=True,
        ),
    )


def downgrade() -> None:
    op.drop_table("favoritas")
    op.drop_table("usuarios")
