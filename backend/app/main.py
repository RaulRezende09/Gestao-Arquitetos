"""Ponto de entrada da API FastAPI: configuração de app, CORS e rotas."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import settings
from app.core.limiter import limiter
from app.routers import auth, etapas, notificacoes, projetos

app = FastAPI(
    title="Gestão de Projetos Arquitetônicos",
    description="API REST para gestão de projetos e etapas em quadro Kanban.",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    # Sem cookies/sessão: o JWT viaja no header Authorization, então não precisamos
    # de allow_credentials=True (o que também nos permite aceitar a origem "null",
    # usada pelo navegador quando o frontend é aberto direto como arquivo local).
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projetos.router)
app.include_router(etapas.router)
app.include_router(notificacoes.router)


@app.get("/", tags=["Status"])
def raiz() -> dict[str, str]:
    return {"status": "ok", "servico": "Gestão de Projetos Arquitetônicos"}


@app.get("/health", tags=["Status"])
def health() -> dict[str, str]:
    return {"status": "healthy"}
