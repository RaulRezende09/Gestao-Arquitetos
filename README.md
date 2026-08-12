# Gestão de Projetos Arquitetônicos

MVP de um sistema de gestão de projetos para escritórios de arquitetura, estilo Trello simplificado: quadro Kanban por projeto, etapas com prazos e dependências, recálculo automático de atrasos e notificações.

## Stack

- **Backend:** Python 3.12+ / FastAPI / SQLAlchemy 2.x / Alembic / Pydantic v2
- **Auth:** JWT (python-jose) + bcrypt (passlib), access token de 30 min + refresh token de 7 dias
- **Banco:** PostgreSQL
- **Frontend:** HTML5 + CSS puro + Vue 3 (via CDN, sem build) — abre direto no navegador ou servido estaticamente
- **Deploy:** Docker + Docker Compose (self-hosted) ou free tiers (ver seção Deploy)

## Estrutura do projeto

```
Gestao-Arquitetos/
  backend/
    app/
      main.py            # app FastAPI, CORS, rate limit, inclusão dos routers
      models.py           # modelos SQLAlchemy (Usuario, Projeto, Etapa, Notificacao, RefreshToken)
      schemas.py           # schemas Pydantic (entrada/saída da API)
      crud.py              # acesso a dados + regra de recálculo de prazos
      auth.py              # login, emissão/rotação de tokens
      dependencies.py      # usuário autenticado, isolamento multi-tenant
      database.py          # engine/sessão SQLAlchemy
      core/
        config.py          # settings (variáveis de ambiente)
        security.py        # hash de senha, criação/validação de JWT
        limiter.py          # rate limiting (slowapi)
      routers/
        auth.py             # registro, login, refresh, logout, /me
        projetos.py          # CRUD de projetos
        etapas.py             # CRUD de etapas + mover status + filtros
        notificacoes.py        # listar / marcar notificação como lida
    alembic/                    # migrations
    schema.sql                   # DDL gerado a partir da migration (referência)
    requirements.txt
    Dockerfile
    .env.example
  frontend/
    index.html            # SPA (Vue 3 via CDN)
    css/style.css
    js/
      api.js               # cliente HTTP, tokens JWT, renovação automática
      auth.js              # login/registro/logout
      projetos.js           # CRUD de projetos
      etapas.js              # CRUD de etapas, status, notificações
      kanban.js               # app Vue: login, dashboard, quadro Kanban
  docker-compose.yml
  .env.example              # variáveis usadas pelo docker-compose.yml
  README.md
  MANUAL_USUARIO.md
```

## Como rodar localmente

### Opção 1 — Docker Compose (recomendado, 1 comando)

Sobe PostgreSQL, backend (aplicando as migrations automaticamente) e o frontend servido por Nginx.

```bash
cp .env.example .env
# edite o .env e troque SECRET_KEY por um valor aleatório antes de usar em produção
docker compose up --build
```

- API: http://localhost:8000 (documentação interativa em http://localhost:8000/docs)
- Frontend: http://localhost:8080
- PostgreSQL: localhost:5432 (usuário/senha definidos no `.env`)

### Opção 2 — Manual (sem Docker)

Requer Python 3.12+ e um PostgreSQL rodando localmente.

```bash
# 1. Banco de dados
createdb gestao_arquitetos   # ou crie via psql/pgAdmin

# 2. Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edite .env com a DATABASE_URL do seu Postgres local

alembic upgrade head            # cria as tabelas
uvicorn app.main:app --reload --port 8000

# 3. Frontend (em outro terminal, na raiz do projeto)
cd frontend
python3 -m http.server 5500
# abra http://localhost:5500 no navegador
```

O frontend também funciona abrindo `frontend/index.html` **diretamente no navegador** (duplo clique), sem servidor — o backend já está configurado para aceitar essa origem (`file://`) no CORS. Se a API não estiver em `http://localhost:8000`, ajuste a constante `window.API_BASE_URL` no topo do `frontend/index.html`.

## Variáveis de ambiente (`backend/.env`)

| Variável | Descrição | Padrão |
|---|---|---|
| `DATABASE_URL` | String de conexão SQLAlchemy do PostgreSQL | `postgresql+psycopg2://gestao_user:gestao_pass@localhost:5432/gestao_arquitetos` |
| `SECRET_KEY` | Chave usada para assinar os JWT — **troque em produção** | — |
| `ALGORITHM` | Algoritmo de assinatura do JWT | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do access token | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Validade do refresh token | `7` |
| `CORS_ORIGINS` | Origens do frontend autorizadas (separadas por vírgula) | inclui `null` (arquivo local) e `localhost:5500`/`8080` |
| `ENVIRONMENT` | `development` ou `production` | `development` |

Gere uma `SECRET_KEY` forte com:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Migrations (Alembic)

```bash
cd backend
alembic upgrade head              # aplica todas as migrations pendentes
alembic revision --autogenerate -m "descrição"   # gera uma nova migration a partir dos models
alembic downgrade -1              # desfaz a última migration
```

O arquivo `backend/schema.sql` contém o DDL equivalente (gerado com `alembic upgrade head --sql`), útil como referência ou para aplicar manualmente via `psql`.

## Documentação da API

Com o backend rodando, a documentação interativa (Swagger UI) fica em `http://localhost:8000/docs`, e o schema OpenAPI em `/openapi.json`.

Principais endpoints:

| Método | Rota | Descrição |
|---|---|---|
| POST | `/auth/registro` | Criar conta |
| POST | `/auth/login` | Login (retorna access + refresh token) |
| POST | `/auth/refresh` | Renova o access token (rotaciona o refresh token) |
| POST | `/auth/logout` | Revoga o refresh token |
| GET | `/auth/me` | Dados do usuário autenticado |
| GET/POST | `/projetos` | Listar / criar projetos (apenas os seus) |
| GET/PUT/DELETE | `/projetos/{id}` | Detalhe / editar / excluir projeto |
| GET/POST | `/projetos/{id}/etapas` | Listar (com filtros `status`, `responsavel_id`, `busca`) / criar etapas |
| GET/PUT/DELETE | `/etapas/{id}` | Detalhe / editar / excluir etapa |
| PATCH | `/etapas/{id}/status` | Mover etapa entre colunas do Kanban |
| GET | `/notificacoes` | Listar notificações (filtro `apenas_nao_lidas`) |
| PATCH | `/notificacoes/{id}/lida` | Marcar notificação como lida |

## Segurança implementada

- Senhas com hash bcrypt (nunca armazenadas em texto puro)
- JWT com access token de curta duração (30 min) + refresh token (7 dias), armazenado no banco para permitir revogação (logout) e rotacionado a cada uso
- CORS restrito às origens configuradas em `CORS_ORIGINS`
- Validação de toda entrada/saída da API via Pydantic v2
- Rate limiting básico (slowapi) em login/registro/refresh, para dificultar brute-force
- Isolamento multi-tenant: todo acesso a projeto/etapa verifica se o usuário é dono ou membro (403/404 caso contrário)
- Tokens armazenados em `localStorage` no frontend — mitigação de XSS: toda renderização usa interpolação de texto do Vue (`{{ }}`), que escapa HTML automaticamente; o código nunca usa `v-html` com dados vindos da API

## Regras de negócio: prazos e dependências

- Etapas podem depender de outra etapa do mesmo projeto (`dependencia_etapa_id`)
- Sempre que uma etapa é detectada como atrasada — automaticamente (prazo `data_fim` vencido e não concluída) ou manualmente (arrastar card para "Atrasado"/editar prazo) — o atraso em dias é calculado e propagado para todas as etapas dependentes downstream, empurrando `data_inicio`/`data_fim` na mesma proporção e marcando-as como atrasadas também
- Etapas já concluídas nunca são alteradas pela cascata
- Notificações de "prazo próximo" (3 dias antes do vencimento) e "atraso" são geradas para o responsável de cada etapa afetada

## Deploy gratuito (sem custo)

### Render.com (recomendado — via Blueprint, 1 clique)

O repositório já inclui um `render.yaml` que provisiona os três recursos de uma vez: banco Postgres, backend (Docker) e frontend (site estático), todos no free tier.

1. Crie uma conta em [render.com](https://render.com) e conecte sua conta do GitHub.
2. No dashboard, clique em **New > Blueprint**, selecione o repositório `RaulRezende09/Gestao-Arquitetos` e confirme. O Render lê o `render.yaml` e mostra os 3 recursos a criar (`gestao-arquitetos-backend`, `gestao-arquitetos-frontend`, `gestao-arquitetos-db`) — clique em **Apply**.
3. O Render provisiona o banco, builda a imagem Docker do backend (rodando `alembic upgrade head` automaticamente a cada deploy) e publica o frontend estático. A primeira build leva alguns minutos.
4. `SECRET_KEY` é gerada automaticamente pelo Render (`generateValue: true`) e `DATABASE_URL` é preenchida automaticamente a partir do banco criado — não precisa configurar nada manualmente.
5. O frontend (`frontend/index.html`) já detecta sozinho a URL do backend quando publicado em `gestao-arquitetos-frontend.onrender.com` (ver `window.API_BASE_URL` no final do arquivo). **Se o Render sufixar os nomes dos serviços** (porque já existem globalmente, ex. `gestao-arquitetos-backend-ab12`), você precisa:
   - Atualizar `CORS_ORIGINS` no serviço `gestao-arquitetos-backend` (aba *Environment*) com a URL real do frontend;
   - Atualizar o `host`/`API_BASE_URL` em `frontend/index.html` com a URL real do backend, commitar e dar push (o Render redeploya automaticamente).
6. Acesse a URL do serviço `gestao-arquitetos-frontend` — pronto, o sistema está no ar com HTTPS automático.

> Free tier do Render: os serviços web "dormem" após um período de inatividade e o banco free tem prazo de expiração — confira as condições atuais em [render.com/pricing](https://render.com/pricing) antes de usar em produção real.

### Oracle Cloud "Always Free" + DuckDNS + Caddy (self-hosted, sem prazo de validade)

Alternativa para quem quer hospedagem gratuita **sem data de expiração** (diferente do free tier do Render/Railway, que tem prazo). Usa uma VM sempre-gratuita da Oracle Cloud rodando o `docker-compose.prod.yml` deste repositório, com HTTPS automático via [Caddy](https://caddyserver.com).

Já está tudo preparado no repositório:
- `docker-compose.prod.yml` — sobe banco + backend + frontend + Caddy (proxy reverso com HTTPS automático), sem expor Postgres/backend/frontend diretamente — só o Caddy fica exposto (portas 80/443)
- `Caddyfile` — roteia `/api/*` para o backend (removendo o prefixo) e o restante para o frontend, tudo na mesma origem (sem precisar configurar CORS entre domínios)
- `frontend/index.html` já detecta esse cenário sozinho e usa `same-origin + /api` como `API_BASE_URL` automaticamente

O que só você consegue fazer (contas e configurações fora deste repositório):

1. **Criar a VM:** conta na [Oracle Cloud](https://www.oracle.com/cloud/free/) → **Create a VM instance** → escolha a forma "Always Free" (Ampere A1, ARM) → Ubuntu → crie/anote um IP público (reserve-o como *fixo*, não efêmero, para não mudar depois).
2. **Abrir as portas:** no console da Oracle, libere 80 e 443 na *Security List/NSG* da VPC **e** no firewall do próprio Ubuntu (`sudo ufw allow 80,443/tcp` ou `iptables`, dependendo da imagem).
3. **Domínio grátis:** crie uma conta em [duckdns.org](https://www.duckdns.org), gere um subdomínio (ex. `seuescritorio.duckdns.org`) e aponte para o IP público da VM. O DuckDNS oferece um script simples para manter o IP atualizado caso ele mude.
4. **Instalar Docker na VM** (via SSH):
   ```bash
   curl -fsSL https://get.docker.com | sudo sh
   sudo usermod -aG docker $USER && newgrp docker
   ```
5. **Subir o projeto:**
   ```bash
   git clone https://github.com/RaulRezende09/Gestao-Arquitetos.git
   cd Gestao-Arquitetos
   cp .env.example .env
   # edite o .env: DOMINIO=seuescritorio.duckdns.org, SECRET_KEY (gere uma forte),
   # e troque as senhas do Postgres
   docker compose -f docker-compose.prod.yml up -d --build
   ```
6. Acesse `https://seuescritorio.duckdns.org` — o Caddy emite o certificado HTTPS automaticamente na primeira requisição.

> Diferente do Render, aqui não há sono automático nem expiração — mas você é responsável pela manutenção do servidor (atualizações do SO, monitoramento, backup do volume `postgres_data`).

### Alternativa manual (outras plataformas)

1. **Banco de dados:** [Supabase](https://supabase.com) (PostgreSQL free tier) — copie a *Connection String* e use como `DATABASE_URL` (o backend já normaliza `postgres://`/`postgresql://` para o driver correto).
2. **Backend:** [Fly.io](https://fly.io) ou qualquer serviço que suporte Docker — use `backend/Dockerfile`, configure as variáveis de ambiente da tabela acima.
3. **Frontend:** [Netlify](https://netlify.com), [Vercel](https://vercel.com) ou [Cloudflare Pages](https://pages.cloudflare.com) — aponte para a pasta `frontend/` (sem build step). Depois do deploy, edite `window.API_BASE_URL` em `frontend/index.html` para a URL pública do backend.
4. Atualize `CORS_ORIGINS` no backend com a URL final do frontend.

## Testes manuais

Veja o checklist completo em [`MANUAL_USUARIO.md`](MANUAL_USUARIO.md#roteiro-de-testes-manuais).

## Limitações conhecidas do MVP

- Sem paginação nas listagens (adequado para o volume esperado de um escritório pequeno/médio)
- Sem exportação para CSV/PDF
- Sem papel de `admin` com permissões diferenciadas implementadas na API (o campo existe no modelo para evolução futura)
- Sem testes automatizados (apenas testes manuais, conforme escopo do MVP)
