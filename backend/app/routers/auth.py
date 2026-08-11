"""Endpoints de autenticação: registro, login, refresh e logout."""
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated

from fastapi import Depends

from app import auth, crud, schemas
from app.core.limiter import limiter
from app.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/registro", response_model=schemas.UsuarioOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def registrar(request: Request, dados: schemas.UsuarioCreate, db: DbSession) -> schemas.UsuarioOut:
    if crud.get_usuario_por_email(db, dados.email) is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email já cadastrado")
    usuario = crud.criar_usuario(db, dados)
    return schemas.UsuarioOut.model_validate(usuario)


@router.post("/login", response_model=schemas.Token)
@limiter.limit("10/minute")
def login(
    request: Request,
    db: DbSession,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> schemas.Token:
    usuario = auth.autenticar_usuario(db, form_data.username, form_data.password)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return auth.gerar_par_tokens(db, usuario)


@router.post("/refresh", response_model=schemas.Token)
@limiter.limit("20/minute")
def refresh(request: Request, dados: schemas.RefreshRequest, db: DbSession) -> schemas.Token:
    novo_par = auth.renovar_tokens(db, dados.refresh_token)
    if novo_par is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido ou expirado")
    return novo_par


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(dados: schemas.RefreshRequest, db: DbSession) -> None:
    auth.logout(db, dados.refresh_token)


@router.get("/me", response_model=schemas.UsuarioOut)
def eu(usuario: CurrentUser) -> schemas.UsuarioOut:
    return schemas.UsuarioOut.model_validate(usuario)
