"""Modelos SQLAlchemy 2.x (estilo tipado com Mapped/mapped_column)."""
import enum
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Column, Date, DateTime, Enum, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class PapelUsuario(str, enum.Enum):
    admin = "admin"
    membro = "membro"


class StatusEtapa(str, enum.Enum):
    a_fazer = "a_fazer"
    em_andamento = "em_andamento"
    concluido = "concluido"
    atrasado = "atrasado"


# Tabela associativa: membros de um projeto (além do dono, que fica em Projeto.usuario_id)
projeto_membros = Table(
    "projeto_membros",
    Base.metadata,
    Column("projeto_id", Integer, ForeignKey("projetos.id", ondelete="CASCADE"), primary_key=True),
    Column("usuario_id", Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True),
)


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    papel: Mapped[PapelUsuario] = mapped_column(Enum(PapelUsuario, name="papel_usuario"), default=PapelUsuario.membro, nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora, nullable=False)

    projetos_dono: Mapped[list["Projeto"]] = relationship(back_populates="dono", foreign_keys="Projeto.usuario_id")
    projetos_membro: Mapped[list["Projeto"]] = relationship(secondary=projeto_membros, back_populates="membros")
    etapas_responsavel: Mapped[list["Etapa"]] = relationship(back_populates="responsavel")
    notificacoes: Mapped[list["Notificacao"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")


class RefreshToken(Base):
    """Refresh tokens emitidos, armazenados para permitir revogação/logout."""

    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    token: Mapped[str] = mapped_column(String(512), unique=True, index=True, nullable=False)
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revogado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora, nullable=False)

    usuario: Mapped["Usuario"] = relationship(back_populates="refresh_tokens")


class Projeto(Base):
    __tablename__ = "projetos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(200), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    cliente_nome: Mapped[str | None] = mapped_column(String(200), nullable=True)
    cliente_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora, nullable=False)

    dono: Mapped["Usuario"] = relationship(back_populates="projetos_dono", foreign_keys=[usuario_id])
    membros: Mapped[list["Usuario"]] = relationship(secondary=projeto_membros, back_populates="projetos_membro")
    etapas: Mapped[list["Etapa"]] = relationship(back_populates="projeto", cascade="all, delete-orphan", order_by="Etapa.ordem")


class Etapa(Base):
    __tablename__ = "etapas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    projeto_id: Mapped[int] = mapped_column(ForeignKey("projetos.id", ondelete="CASCADE"), nullable=False)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_fim: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[StatusEtapa] = mapped_column(Enum(StatusEtapa, name="status_etapa"), default=StatusEtapa.a_fazer, nullable=False)
    responsavel_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    dependencia_etapa_id: Mapped[int | None] = mapped_column(ForeignKey("etapas.id", ondelete="SET NULL"), nullable=True)
    ordem: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora, nullable=False)

    projeto: Mapped["Projeto"] = relationship(back_populates="etapas")
    responsavel: Mapped["Usuario | None"] = relationship(back_populates="etapas_responsavel", foreign_keys=[responsavel_id])
    dependencia: Mapped["Etapa | None"] = relationship(remote_side=[id], foreign_keys=[dependencia_etapa_id])


class Notificacao(Base):
    __tablename__ = "notificacoes"
    __table_args__ = (UniqueConstraint("usuario_id", "etapa_id", "tipo", name="uq_notificacao_usuario_etapa_tipo"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    etapa_id: Mapped[int | None] = mapped_column(ForeignKey("etapas.id", ondelete="CASCADE"), nullable=True)
    tipo: Mapped[str] = mapped_column(String(30), default="geral", nullable=False)
    mensagem: Mapped[str] = mapped_column(Text, nullable=False)
    lida: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora, nullable=False)

    usuario: Mapped["Usuario"] = relationship(back_populates="notificacoes")
