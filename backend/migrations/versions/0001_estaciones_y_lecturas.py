"""Tablas de estaciones y lecturas diarias."""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "estaciones",
        sa.Column("codigo", sa.String(10), primary_key=True),
        sa.Column("red", sa.String(10), nullable=False),
        sa.Column("paraje", sa.String(100), nullable=False),
        sa.Column("municipio", sa.String(100), nullable=False),
        sa.Column("latitud", sa.Float, nullable=False),
        sa.Column("longitud", sa.Float, nullable=False),
        sa.Column("altitud", sa.Integer, nullable=False),
    )
    op.create_table(
        "lecturas_diarias",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "estacion_codigo",
            sa.String(10),
            sa.ForeignKey("estaciones.codigo"),
            nullable=False,
        ),
        sa.Column("fecha", sa.Date, nullable=False),
        sa.Column("temp_media", sa.Float),
        sa.Column("temp_max", sa.Float),
        sa.Column("temp_min", sa.Float),
        sa.Column("humedad_media", sa.Float),
        sa.Column("precipitacion", sa.Float),
        sa.Column("evapotranspiracion", sa.Float),
        sa.UniqueConstraint("estacion_codigo", "fecha", name="uq_lectura_estacion_fecha"),
    )


def downgrade() -> None:
    op.drop_table("lecturas_diarias")
    op.drop_table("estaciones")
