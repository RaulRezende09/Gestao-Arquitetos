"""Endpoints CRUD de Etapas, incluindo movimentação de status no quadro Kanban."""
from fastapi import APIRouter, HTTPException, Query, status

from app import crud, models, schemas
from app.dependencies import DbSession, EtapaAutorizada, ProjetoAutorizado

router = APIRouter(tags=["Etapas"])


def _validar_referencias(db: DbSession, projeto_id: int, dados, etapa_id: int | None = None) -> None:
    """Garante que responsável e dependência (quando informados) são válidos e pertencem ao mesmo projeto."""
    responsavel_id = getattr(dados, "responsavel_id", None)
    if responsavel_id is not None:
        if crud.get_usuario_por_id(db, responsavel_id) is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Responsável informado não existe")

    dependencia_id = getattr(dados, "dependencia_etapa_id", None)
    if dependencia_id is not None:
        if dependencia_id == etapa_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uma etapa não pode depender de si mesma")
        dependencia = crud.get_etapa(db, dependencia_id)
        if dependencia is None or dependencia.projeto_id != projeto_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Etapa de dependência inválida para este projeto"
            )


@router.post("/projetos/{projeto_id}/etapas", response_model=schemas.EtapaOut, status_code=status.HTTP_201_CREATED)
def criar_etapa(dados: schemas.EtapaCreate, projeto: ProjetoAutorizado, db: DbSession) -> schemas.EtapaOut:
    _validar_referencias(db, projeto.id, dados)
    etapa = crud.criar_etapa(db, projeto.id, dados)
    return schemas.EtapaOut.model_validate(etapa)


@router.get("/projetos/{projeto_id}/etapas", response_model=list[schemas.EtapaOut])
def listar_etapas(
    projeto: ProjetoAutorizado,
    db: DbSession,
    status_filtro: models.StatusEtapa | None = Query(default=None, alias="status"),
    responsavel_id: int | None = Query(default=None),
    busca: str | None = Query(default=None, description="Busca por título da etapa"),
) -> list[schemas.EtapaOut]:
    crud.verificar_e_atualizar_atrasos(db, projeto.id)
    crud.verificar_prazos_proximos(db, projeto.id)
    etapas = crud.listar_etapas_do_projeto(db, projeto.id, status=status_filtro, responsavel_id=responsavel_id, busca=busca)
    return [schemas.EtapaOut.model_validate(e) for e in etapas]


@router.get("/etapas/{etapa_id}", response_model=schemas.EtapaOut)
def obter_etapa(etapa: EtapaAutorizada) -> schemas.EtapaOut:
    return schemas.EtapaOut.model_validate(etapa)


@router.put("/etapas/{etapa_id}", response_model=schemas.EtapaOut)
def editar_etapa(dados: schemas.EtapaUpdate, etapa: EtapaAutorizada, db: DbSession) -> schemas.EtapaOut:
    _validar_referencias(db, etapa.projeto_id, dados, etapa_id=etapa.id)
    data_fim_anterior = etapa.data_fim
    etapa_atualizada = crud.atualizar_etapa(db, etapa, dados)
    crud.recalcular_e_propagar_atraso(db, etapa_atualizada, data_fim_anterior)
    return schemas.EtapaOut.model_validate(etapa_atualizada)


@router.patch("/etapas/{etapa_id}/status", response_model=schemas.EtapaOut)
def mover_status_etapa(dados: schemas.EtapaMoveStatus, etapa: EtapaAutorizada, db: DbSession) -> schemas.EtapaOut:
    data_fim_anterior = etapa.data_fim
    etapa_atualizada = crud.atualizar_etapa(db, etapa, schemas.EtapaUpdate(status=dados.status))
    crud.recalcular_e_propagar_atraso(db, etapa_atualizada, data_fim_anterior)
    return schemas.EtapaOut.model_validate(etapa_atualizada)


@router.delete("/etapas/{etapa_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_etapa(etapa: EtapaAutorizada, db: DbSession) -> None:
    crud.excluir_etapa(db, etapa)
