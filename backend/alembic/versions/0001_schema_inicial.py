"""schema inicial: usuarios, projetos, etapas, notificacoes, refresh_tokens, projeto_membros

Revision ID: 0001
Revises:
Create Date: 2026-08-11
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

papel_usuario_enum = postgresql.ENUM("admin", "membro", name="papel_usuario")
status_etapa_enum = postgresql.ENUM("a_fazer", "em_andamento", "concluido", "atrasado", name="status_etapa")


def upgrade() -> None:
    bind = op.get_bind()
    papel_usuario_enum.create(bind, checkfirst=True)
    status_etapa_enum.create(bind, checkfirst=True)

    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("senha_hash", sa.String(255), nullable=False),
        sa.Column(
            "papel",
            postgresql.ENUM("admin", "membro", name="papel_usuario", create_type=False),
            nullable=False,
            server_default="membro",
        ),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_usuarios_email", "usuarios", ["email"], unique=True)

    op.create_table(
        "projetos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(200), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("cliente_nome", sa.String(200), nullable=True),
        sa.Column("cliente_email", sa.String(255), nullable=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token", sa.String(512), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revogado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_refresh_tokens_token", "refresh_tokens", ["token"], unique=True)

    op.create_table(
        "etapas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("projeto_id", sa.Integer(), sa.ForeignKey("projetos.id", ondelete="CASCADE"), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("data_inicio", sa.Date(), nullable=True),
        sa.Column("data_fim", sa.Date(), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM("a_fazer", "em_andamento", "concluido", "atrasado", name="status_etapa", create_type=False),
            nullable=False,
            server_default="a_fazer",
        ),
        sa.Column("responsavel_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True),
        sa.Column("dependencia_etapa_id", sa.Integer(), sa.ForeignKey("etapas.id", ondelete="SET NULL"), nullable=True),
        sa.Column("ordem", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "projeto_membros",
        sa.Column("projeto_id", sa.Integer(), sa.ForeignKey("projetos.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "notificacoes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("etapa_id", sa.Integer(), sa.ForeignKey("etapas.id", ondelete="CASCADE"), nullable=True),
        sa.Column("tipo", sa.String(30), nullable=False, server_default="geral"),
        sa.Column("mensagem", sa.Text(), nullable=False),
        sa.Column("lida", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("criada_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("usuario_id", "etapa_id", "tipo", name="uq_notificacao_usuario_etapa_tipo"),
    )


def downgrade() -> None:
    op.drop_table("notificacoes")
    op.drop_table("projeto_membros")
    op.drop_table("etapas")
    op.drop_index("ix_refresh_tokens_token", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_table("projetos")
    op.drop_index("ix_usuarios_email", table_name="usuarios")
    op.drop_table("usuarios")

    bind = op.get_bind()
    status_etapa_enum.drop(bind, checkfirst=True)
    papel_usuario_enum.drop(bind, checkfirst=True)
