BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TYPE papel_usuario AS ENUM ('admin', 'membro');

CREATE TYPE status_etapa AS ENUM ('a_fazer', 'em_andamento', 'concluido', 'atrasado');

CREATE TABLE usuarios (
    id SERIAL NOT NULL, 
    nome VARCHAR(120) NOT NULL, 
    email VARCHAR(255) NOT NULL, 
    senha_hash VARCHAR(255) NOT NULL, 
    papel papel_usuario DEFAULT 'membro' NOT NULL, 
    ativo BOOLEAN DEFAULT true NOT NULL, 
    criado_em TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_usuarios_email ON usuarios (email);

CREATE TABLE projetos (
    id SERIAL NOT NULL, 
    nome VARCHAR(200) NOT NULL, 
    descricao TEXT, 
    cliente_nome VARCHAR(200), 
    cliente_email VARCHAR(255), 
    usuario_id INTEGER NOT NULL, 
    criado_em TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE
);

CREATE TABLE refresh_tokens (
    id SERIAL NOT NULL, 
    usuario_id INTEGER NOT NULL, 
    token VARCHAR(512) NOT NULL, 
    expira_em TIMESTAMP WITH TIME ZONE NOT NULL, 
    revogado BOOLEAN DEFAULT false NOT NULL, 
    criado_em TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX ix_refresh_tokens_token ON refresh_tokens (token);

CREATE TABLE etapas (
    id SERIAL NOT NULL, 
    projeto_id INTEGER NOT NULL, 
    titulo VARCHAR(200) NOT NULL, 
    descricao TEXT, 
    data_inicio DATE, 
    data_fim DATE, 
    status status_etapa DEFAULT 'a_fazer' NOT NULL, 
    responsavel_id INTEGER, 
    dependencia_etapa_id INTEGER, 
    ordem INTEGER DEFAULT '0' NOT NULL, 
    criado_em TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(projeto_id) REFERENCES projetos (id) ON DELETE CASCADE, 
    FOREIGN KEY(responsavel_id) REFERENCES usuarios (id) ON DELETE SET NULL, 
    FOREIGN KEY(dependencia_etapa_id) REFERENCES etapas (id) ON DELETE SET NULL
);

CREATE TABLE projeto_membros (
    projeto_id INTEGER NOT NULL, 
    usuario_id INTEGER NOT NULL, 
    PRIMARY KEY (projeto_id, usuario_id), 
    FOREIGN KEY(projeto_id) REFERENCES projetos (id) ON DELETE CASCADE, 
    FOREIGN KEY(usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE
);

CREATE TABLE notificacoes (
    id SERIAL NOT NULL, 
    usuario_id INTEGER NOT NULL, 
    etapa_id INTEGER, 
    tipo VARCHAR(30) DEFAULT 'geral' NOT NULL, 
    mensagem TEXT NOT NULL, 
    lida BOOLEAN DEFAULT false NOT NULL, 
    criada_em TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_notificacao_usuario_etapa_tipo UNIQUE (usuario_id, etapa_id, tipo), 
    FOREIGN KEY(usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE, 
    FOREIGN KEY(etapa_id) REFERENCES etapas (id) ON DELETE CASCADE
);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

COMMIT;

