"""Chat de Telegram de cada usuario y registro de alertas enviadas."""

from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("telegram_chat_id", sa.BigInteger))
    op.add_column("usuarios", sa.Column("telegram_codigo", sa.String(64)))
    op.add_column("usuarios", sa.Column("telegram_codigo_caduca", sa.DateTime(timezone=True)))
    op.create_unique_constraint("uq_usuario_telegram_codigo", "usuarios", ["telegram_codigo"])
    op.create_table(
        "alertas_enviadas",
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
        sa.Column("fecha", sa.Date, primary_key=True),
        sa.Column("tipo", sa.String(10), primary_key=True),
        sa.Column(
            "enviada_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("alertas_enviadas")
    op.drop_constraint("uq_usuario_telegram_codigo", "usuarios")
    op.drop_column("usuarios", "telegram_codigo_caduca")
    op.drop_column("usuarios", "telegram_codigo")
    op.drop_column("usuarios", "telegram_chat_id")
