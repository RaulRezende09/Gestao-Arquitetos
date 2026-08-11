"""Funções de acesso a dados (consultas e persistência) usadas pelos routers."""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.core.security import hash_senha


# ---------- Usuario ----------


def get_usuario_por_email(db: Session, email: str) -> models.Usuario | None:
    return db.scalar(select(models.Usuario).where(models.Usuario.email == email))


def get_usuario_por_id(db: Session, usuario_id: int) -> models.Usuario | None:
    return db.get(models.Usuario, usuario_id)


def criar_usuario(db: Session, dados: schemas.UsuarioCreate) -> models.Usuario:
    usuario = models.Usuario(nome=dados.nome, email=dados.email, senha_hash=hash_senha(dados.senha))
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


# ---------- RefreshToken ----------


def salvar_refresh_token(db: Session, usuario_id: int, token: str, expira_em: datetime) -> models.RefreshToken:
    registro = models.RefreshToken(usuario_id=usuario_id, token=token, expira_em=expira_em)
    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro


def get_refresh_token(db: Session, token: str) -> models.RefreshToken | None:
    return db.scalar(select(models.RefreshToken).where(models.RefreshToken.token == token))


def revogar_refresh_token(db: Session, registro: models.RefreshToken) -> None:
    registro.revogado = True
    db.commit()


def refresh_token_valido(registro: models.RefreshToken | None) -> bool:
    if registro is None or registro.revogado:
        return False
    expira_em = registro.expira_em
    if expira_em.tzinfo is None:
        expira_em = expira_em.replace(tzinfo=timezone.utc)
    return expira_em > datetime.now(timezone.utc)


# ---------- Projeto ----------


def usuario_tem_acesso_projeto(usuario: models.Usuario, projeto: models.Projeto) -> bool:
    """Regra de isolamento: usuário só acessa projetos dos quais é dono ou membro."""
    if projeto.usuario_id == usuario.id:
        return True
    return any(m.id == usuario.id for m in projeto.membros)


def listar_projetos_do_usuario(db: Session, usuario: models.Usuario) -> list[models.Projeto]:
    stmt = (
        select(models.Projeto)
        .outerjoin(models.projeto_membros, models.Projeto.id == models.projeto_membros.c.projeto_id)
        .where(
            (models.Projeto.usuario_id == usuario.id) | (models.projeto_membros.c.usuario_id == usuario.id)
        )
        .distinct()
        .order_by(models.Projeto.criado_em.desc())
    )
    return list(db.scalars(stmt).all())


def get_projeto(db: Session, projeto_id: int) -> models.Projeto | None:
    return db.get(models.Projeto, projeto_id)


def _sincronizar_membros(db: Session, projeto: models.Projeto, emails: list[str]) -> None:
    membros = []
    for email in emails:
        usuario = get_usuario_por_email(db, email)
        if usuario is not None:
            membros.append(usuario)
    projeto.membros = membros


def criar_projeto(db: Session, dados: schemas.ProjetoCreate, dono: models.Usuario) -> models.Projeto:
    projeto = models.Projeto(
        nome=dados.nome,
        descricao=dados.descricao,
        cliente_nome=dados.cliente_nome,
        cliente_email=dados.cliente_email,
        usuario_id=dono.id,
    )
    db.add(projeto)
    db.flush()
    _sincronizar_membros(db, projeto, dados.membros_emails)
    db.commit()
    db.refresh(projeto)
    return projeto


def atualizar_projeto(db: Session, projeto: models.Projeto, dados: schemas.ProjetoUpdate) -> models.Projeto:
    dados_dict = dados.model_dump(exclude_unset=True, exclude={"membros_emails"})
    for campo, valor in dados_dict.items():
        setattr(projeto, campo, valor)
    if dados.membros_emails is not None:
        _sincronizar_membros(db, projeto, dados.membros_emails)
    db.commit()
    db.refresh(projeto)
    return projeto


def excluir_projeto(db: Session, projeto: models.Projeto) -> None:
    db.delete(projeto)
    db.commit()


# ---------- Etapa ----------


def get_etapa(db: Session, etapa_id: int) -> models.Etapa | None:
    return db.get(models.Etapa, etapa_id)


def listar_etapas_do_projeto(
    db: Session,
    projeto_id: int,
    status: models.StatusEtapa | None = None,
    responsavel_id: int | None = None,
    busca: str | None = None,
) -> list[models.Etapa]:
    stmt = select(models.Etapa).where(models.Etapa.projeto_id == projeto_id)
    if status is not None:
        stmt = stmt.where(models.Etapa.status == status)
    if responsavel_id is not None:
        stmt = stmt.where(models.Etapa.responsavel_id == responsavel_id)
    if busca:
        termo = f"%{busca.lower()}%"
        stmt = stmt.where(models.Etapa.titulo.ilike(termo))
    stmt = stmt.order_by(models.Etapa.ordem, models.Etapa.id)
    return list(db.scalars(stmt).all())


def criar_etapa(db: Session, projeto_id: int, dados: schemas.EtapaCreate) -> models.Etapa:
    etapa = models.Etapa(projeto_id=projeto_id, **dados.model_dump())
    db.add(etapa)
    db.commit()
    db.refresh(etapa)
    return etapa


def atualizar_etapa(db: Session, etapa: models.Etapa, dados: schemas.EtapaUpdate) -> models.Etapa:
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(etapa, campo, valor)
    db.commit()
    db.refresh(etapa)
    return etapa


def excluir_etapa(db: Session, etapa: models.Etapa) -> None:
    db.delete(etapa)
    db.commit()


def etapas_dependentes_diretas(db: Session, etapa_id: int) -> list[models.Etapa]:
    stmt = select(models.Etapa).where(models.Etapa.dependencia_etapa_id == etapa_id)
    return list(db.scalars(stmt).all())


# ---------- Notificacao ----------


def criar_notificacao(
    db: Session, usuario_id: int, mensagem: str, tipo: str = "geral", etapa_id: int | None = None
) -> models.Notificacao | None:
    """Cria notificação evitando duplicidade (mesmo usuário+etapa+tipo)."""
    if etapa_id is not None:
        existente = db.scalar(
            select(models.Notificacao).where(
                models.Notificacao.usuario_id == usuario_id,
                models.Notificacao.etapa_id == etapa_id,
                models.Notificacao.tipo == tipo,
            )
        )
        if existente is not None:
            return None
    notificacao = models.Notificacao(usuario_id=usuario_id, mensagem=mensagem, tipo=tipo, etapa_id=etapa_id)
    db.add(notificacao)
    db.commit()
    db.refresh(notificacao)
    return notificacao


def get_notificacao(db: Session, notificacao_id: int) -> models.Notificacao | None:
    return db.get(models.Notificacao, notificacao_id)


def listar_notificacoes(db: Session, usuario_id: int, apenas_nao_lidas: bool = False) -> list[models.Notificacao]:
    stmt = select(models.Notificacao).where(models.Notificacao.usuario_id == usuario_id)
    if apenas_nao_lidas:
        stmt = stmt.where(models.Notificacao.lida.is_(False))
    stmt = stmt.order_by(models.Notificacao.criada_em.desc())
    return list(db.scalars(stmt).all())


def marcar_notificacao_lida(db: Session, notificacao: models.Notificacao) -> models.Notificacao:
    notificacao.lida = True
    db.commit()
    db.refresh(notificacao)
    return notificacao


# ---------- Recálculo de prazos por dependência (etapas downstream) ----------


def _notificar_atraso(db: Session, etapa: models.Etapa) -> None:
    if etapa.responsavel_id is None:
        return
    prazo = etapa.data_fim.strftime("%d/%m/%Y") if etapa.data_fim else "sem prazo definido"
    criar_notificacao(
        db,
        usuario_id=etapa.responsavel_id,
        mensagem=f"A etapa '{etapa.titulo}' está atrasada. Novo prazo: {prazo}.",
        tipo="atraso",
        etapa_id=etapa.id,
    )


def _propagar_atraso_downstream(db: Session, etapa_id: int, atraso_dias: int, visitados: set[int]) -> None:
    """Empurra data_inicio/data_fim das etapas dependentes diretas (e suas próprias
    dependentes, recursivamente) em `atraso_dias`, marcando-as como atrasadas.
    Etapas já concluídas não são alteradas nem propagam o atraso adiante.
    """
    for dependente in etapas_dependentes_diretas(db, etapa_id):
        if dependente.id in visitados or dependente.status == models.StatusEtapa.concluido:
            continue
        visitados.add(dependente.id)

        if dependente.data_inicio:
            dependente.data_inicio = dependente.data_inicio + timedelta(days=atraso_dias)
        if dependente.data_fim:
            dependente.data_fim = dependente.data_fim + timedelta(days=atraso_dias)
        dependente.status = models.StatusEtapa.atrasado
        db.add(dependente)
        db.flush()

        _notificar_atraso(db, dependente)
        _propagar_atraso_downstream(db, dependente.id, atraso_dias, visitados)


def recalcular_e_propagar_atraso(db: Session, etapa: models.Etapa, data_fim_anterior: date | None) -> None:
    """Se a etapa está (ou passou a estar) atrasada, calcula o atraso em dias e propaga
    para as etapas dependentes downstream, aumentando seus prazos proporcionalmente.

    O atraso é calculado como:
    - a diferença entre o novo data_fim e o data_fim anterior, quando o prazo da
      própria etapa foi adiado explicitamente; ou
    - a diferença entre hoje e o data_fim, quando a etapa é apenas marcada/detectada
      como atrasada sem alteração explícita de prazo (ex.: arrastar card no Kanban).
    """
    if etapa.status != models.StatusEtapa.atrasado:
        return

    hoje = date.today()
    if data_fim_anterior and etapa.data_fim and etapa.data_fim > data_fim_anterior:
        atraso_dias = (etapa.data_fim - data_fim_anterior).days
    elif etapa.data_fim:
        atraso_dias = max(0, (hoje - etapa.data_fim).days)
    else:
        atraso_dias = 0

    _notificar_atraso(db, etapa)

    if atraso_dias <= 0:
        db.commit()
        return

    _propagar_atraso_downstream(db, etapa.id, atraso_dias, visitados={etapa.id})
    db.commit()


def verificar_e_atualizar_atrasos(db: Session, projeto_id: int) -> None:
    """Detecta automaticamente etapas cujo prazo (data_fim) já passou e ainda não
    foram concluídas, marca-as como atrasadas e dispara o recálculo em cascata.
    Chamado sempre que as etapas de um projeto são listadas/consultadas.
    """
    hoje = date.today()
    stmt = select(models.Etapa).where(
        models.Etapa.projeto_id == projeto_id,
        models.Etapa.data_fim.is_not(None),
        models.Etapa.data_fim < hoje,
        models.Etapa.status.not_in([models.StatusEtapa.concluido, models.StatusEtapa.atrasado]),
    )
    etapas_vencidas = list(db.scalars(stmt).all())
    for etapa in etapas_vencidas:
        data_fim_anterior = etapa.data_fim
        etapa.status = models.StatusEtapa.atrasado
        db.add(etapa)
        db.flush()
        recalcular_e_propagar_atraso(db, etapa, data_fim_anterior)


DIAS_ALERTA_PRAZO_PROXIMO = 3


def verificar_prazos_proximos(db: Session, projeto_id: int) -> None:
    """Notifica o responsável de etapas cujo prazo vence nos próximos N dias
    (e que ainda não foram concluídas nem estão atrasadas)."""
    hoje = date.today()
    limite = hoje + timedelta(days=DIAS_ALERTA_PRAZO_PROXIMO)
    stmt = select(models.Etapa).where(
        models.Etapa.projeto_id == projeto_id,
        models.Etapa.data_fim.is_not(None),
        models.Etapa.data_fim >= hoje,
        models.Etapa.data_fim <= limite,
        models.Etapa.responsavel_id.is_not(None),
        models.Etapa.status.not_in([models.StatusEtapa.concluido, models.StatusEtapa.atrasado]),
    )
    for etapa in db.scalars(stmt).all():
        criar_notificacao(
            db,
            usuario_id=etapa.responsavel_id,
            mensagem=f"A etapa '{etapa.titulo}' vence em breve: {etapa.data_fim.strftime('%d/%m/%Y')}.",
            tipo="prazo_proximo",
            etapa_id=etapa.id,
        )
