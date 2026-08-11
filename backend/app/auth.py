"""Lógica de autenticação: login, emissão e renovação de tokens JWT."""
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.core.security import criar_access_token, criar_refresh_token, decodificar_token, verificar_senha


def autenticar_usuario(db: Session, email: str, senha: str) -> models.Usuario | None:
    usuario = crud.get_usuario_por_email(db, email)
    if usuario is None or not usuario.ativo:
        return None
    if not verificar_senha(senha, usuario.senha_hash):
        return None
    return usuario


def gerar_par_tokens(db: Session, usuario: models.Usuario) -> schemas.Token:
    payload = {"sub": str(usuario.id)}
    access_token = criar_access_token(payload)
    refresh_token, expira_em = criar_refresh_token(payload)
    crud.salvar_refresh_token(db, usuario.id, refresh_token, expira_em)
    return schemas.Token(access_token=access_token, refresh_token=refresh_token)


def renovar_tokens(db: Session, refresh_token_str: str) -> schemas.Token | None:
    """Valida o refresh token (JWT + registro no banco), revoga o antigo e emite um novo par (rotação)."""
    payload = decodificar_token(refresh_token_str)
    if payload is None or payload.get("type") != "refresh":
        return None

    registro = crud.get_refresh_token(db, refresh_token_str)
    if not crud.refresh_token_valido(registro):
        return None

    usuario = crud.get_usuario_por_id(db, int(payload["sub"]))
    if usuario is None or not usuario.ativo:
        return None

    crud.revogar_refresh_token(db, registro)
    return gerar_par_tokens(db, usuario)


def logout(db: Session, refresh_token_str: str) -> bool:
    registro = crud.get_refresh_token(db, refresh_token_str)
    if registro is None:
        return False
    crud.revogar_refresh_token(db, registro)
    return True
