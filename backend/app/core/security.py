"""Funções de segurança: hash de senha e criação/validação de JWT."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_senha(senha: str) -> str:
    return pwd_context.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return pwd_context.verify(senha, senha_hash)


def criar_access_token(dados: dict[str, Any]) -> str:
    to_encode = dados.copy()
    expira_em = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expira_em, "type": "access", "jti": uuid.uuid4().hex})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def criar_refresh_token(dados: dict[str, Any]) -> tuple[str, datetime]:
    to_encode = dados.copy()
    expira_em = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    to_encode.update({"exp": expira_em, "type": "refresh", "jti": uuid.uuid4().hex})
    token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return token, expira_em


def decodificar_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None
