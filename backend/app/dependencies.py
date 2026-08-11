"""Dependências reutilizáveis do FastAPI: usuário autenticado e checagem de acesso a projeto."""
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app import crud, models
from app.core.security import decodificar_token
from app.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> models.Usuario:
    credenciais_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas ou expiradas",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decodificar_token(token)
    if payload is None or payload.get("type") != "access":
        raise credenciais_invalidas

    usuario_id = payload.get("sub")
    if usuario_id is None:
        raise credenciais_invalidas

    usuario = crud.get_usuario_por_id(db, int(usuario_id))
    if usuario is None or not usuario.ativo:
        raise credenciais_invalidas

    return usuario


CurrentUser = Annotated[models.Usuario, Depends(get_current_user)]


def get_projeto_autorizado(projeto_id: int, db: DbSession, usuario: CurrentUser) -> models.Projeto:
    """Busca o projeto e garante isolamento multi-tenant: só dono ou membro acessa."""
    projeto = crud.get_projeto(db, projeto_id)
    if projeto is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Projeto não encontrado")
    if not crud.usuario_tem_acesso_projeto(usuario, projeto):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sem acesso a este projeto")
    return projeto


ProjetoAutorizado = Annotated[models.Projeto, Depends(get_projeto_autorizado)]


def get_etapa_autorizada(etapa_id: int, db: DbSession, usuario: CurrentUser) -> models.Etapa:
    """Busca a etapa e garante isolamento multi-tenant via o projeto ao qual ela pertence."""
    etapa = crud.get_etapa(db, etapa_id)
    if etapa is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Etapa não encontrada")
    if not crud.usuario_tem_acesso_projeto(usuario, etapa.projeto):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sem acesso a esta etapa")
    return etapa


EtapaAutorizada = Annotated[models.Etapa, Depends(get_etapa_autorizada)]
