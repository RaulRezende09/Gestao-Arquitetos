"""Schemas Pydantic v2 para validação de entrada/saída da API."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import PapelUsuario, StatusEtapa

# ---------- Usuario ----------


class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=100)


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: EmailStr
    papel: PapelUsuario
    ativo: bool
    criado_em: datetime


# ---------- Auth ----------


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# ---------- Projeto ----------


class ProjetoCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=200)
    descricao: str | None = None
    cliente_nome: str | None = None
    cliente_email: EmailStr | None = None
    membros_emails: list[EmailStr] = Field(default_factory=list)


class ProjetoUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=200)
    descricao: str | None = None
    cliente_nome: str | None = None
    cliente_email: EmailStr | None = None
    membros_emails: list[EmailStr] | None = None


class ProjetoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    descricao: str | None
    cliente_nome: str | None
    cliente_email: str | None
    usuario_id: int
    criado_em: datetime
    dono: UsuarioOut
    membros: list[UsuarioOut]


# ---------- Etapa ----------


class EtapaCreate(BaseModel):
    titulo: str = Field(min_length=2, max_length=200)
    descricao: str | None = None
    data_inicio: date | None = None
    data_fim: date | None = None
    responsavel_id: int | None = None
    dependencia_etapa_id: int | None = None
    ordem: int = 0


class EtapaUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=2, max_length=200)
    descricao: str | None = None
    data_inicio: date | None = None
    data_fim: date | None = None
    status: StatusEtapa | None = None
    responsavel_id: int | None = None
    dependencia_etapa_id: int | None = None
    ordem: int | None = None


class EtapaMoveStatus(BaseModel):
    status: StatusEtapa


class EtapaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    projeto_id: int
    titulo: str
    descricao: str | None
    data_inicio: date | None
    data_fim: date | None
    status: StatusEtapa
    responsavel: UsuarioOut | None
    dependencia_etapa_id: int | None
    ordem: int
    criado_em: datetime


# ---------- Notificacao ----------


class NotificacaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    etapa_id: int | None
    tipo: str
    mensagem: str
    lida: bool
    criada_em: datetime
