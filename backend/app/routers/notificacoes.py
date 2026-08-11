"""Endpoints de Notificações: listagem e marcação como lida."""
from fastapi import APIRouter, HTTPException, Query, status

from app import crud, schemas
from app.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/notificacoes", tags=["Notificações"])


@router.get("", response_model=list[schemas.NotificacaoOut])
def listar_notificacoes(
    db: DbSession,
    usuario: CurrentUser,
    apenas_nao_lidas: bool = Query(default=False),
) -> list[schemas.NotificacaoOut]:
    notificacoes = crud.listar_notificacoes(db, usuario.id, apenas_nao_lidas=apenas_nao_lidas)
    return [schemas.NotificacaoOut.model_validate(n) for n in notificacoes]


@router.patch("/{notificacao_id}/lida", response_model=schemas.NotificacaoOut)
def marcar_lida(notificacao_id: int, db: DbSession, usuario: CurrentUser) -> schemas.NotificacaoOut:
    notificacao = crud.get_notificacao(db, notificacao_id)
    if notificacao is None or notificacao.usuario_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notificação não encontrada")
    notificacao = crud.marcar_notificacao_lida(db, notificacao)
    return schemas.NotificacaoOut.model_validate(notificacao)
