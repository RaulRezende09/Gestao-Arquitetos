"""Endpoints CRUD de Projetos, com isolamento multi-tenant (dono ou membro)."""
from fastapi import APIRouter, HTTPException, status

from app import crud, schemas
from app.dependencies import CurrentUser, DbSession, ProjetoAutorizado

router = APIRouter(prefix="/projetos", tags=["Projetos"])


@router.post("", response_model=schemas.ProjetoOut, status_code=status.HTTP_201_CREATED)
def criar_projeto(dados: schemas.ProjetoCreate, db: DbSession, usuario: CurrentUser) -> schemas.ProjetoOut:
    projeto = crud.criar_projeto(db, dados, dono=usuario)
    return schemas.ProjetoOut.model_validate(projeto)


@router.get("", response_model=list[schemas.ProjetoOut])
def listar_projetos(db: DbSession, usuario: CurrentUser) -> list[schemas.ProjetoOut]:
    projetos = crud.listar_projetos_do_usuario(db, usuario)
    return [schemas.ProjetoOut.model_validate(p) for p in projetos]


@router.get("/{projeto_id}", response_model=schemas.ProjetoOut)
def obter_projeto(projeto: ProjetoAutorizado) -> schemas.ProjetoOut:
    return schemas.ProjetoOut.model_validate(projeto)


@router.put("/{projeto_id}", response_model=schemas.ProjetoOut)
def editar_projeto(
    dados: schemas.ProjetoUpdate, projeto: ProjetoAutorizado, db: DbSession, usuario: CurrentUser
) -> schemas.ProjetoOut:
    if projeto.usuario_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Somente o dono pode editar o projeto")
    projeto_atualizado = crud.atualizar_projeto(db, projeto, dados)
    return schemas.ProjetoOut.model_validate(projeto_atualizado)


@router.delete("/{projeto_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_projeto(projeto: ProjetoAutorizado, db: DbSession, usuario: CurrentUser) -> None:
    if projeto.usuario_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Somente o dono pode excluir o projeto")
    crud.excluir_projeto(db, projeto)
