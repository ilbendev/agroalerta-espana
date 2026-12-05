"""Tabla de previsiones."""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "previsiones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "estacion_codigo",
            sa.String(10),
            sa.ForeignKey("estaciones.codigo"),
            nullable=False,
        ),
        sa.Column("fecha", sa.Date, nullable=False),
        sa.Column("temp_min", sa.Float),
        sa.Column("temp_max", sa.Float),
        sa.Column("precipitacion", sa.Float),
        sa.Column("evapotranspiracion", sa.Float),
        sa.Column(
            "actualizada_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("estacion_codigo", "fecha", name="uq_prevision_estacion_fecha"),
    )


def downgrade() -> None:
    op.drop_table("previsiones")
