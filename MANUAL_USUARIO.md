# Manual do Usuário — Gestão de Projetos Arquitetônicos

Guia rápido de uma página para usar o sistema no dia a dia do escritório.

## O que é o sistema

Um quadro para acompanhar o andamento de cada projeto de arquitetura, dividido em etapas (ex.: Fundação, Estrutura, Acabamento) organizadas em um quadro no estilo Kanban.

## Primeiros passos

1. **Criar conta:** na tela inicial, clique em "Criar conta", informe nome, email e uma senha (mínimo 8 caracteres).
2. **Entrar:** use seu email e senha na tela de login.
3. **Criar um projeto:** no Dashboard ("Meus Projetos"), clique em **+ Novo Projeto** e preencha nome, descrição e dados do cliente. No campo "Membros da equipe", informe os emails (separados por vírgula) das pessoas que também devem ter acesso a esse projeto — elas precisam já ter uma conta criada no sistema.
4. **Abrir o quadro:** clique no card do projeto para abrir o quadro Kanban.

## O quadro Kanban

O quadro tem 4 colunas, representando o andamento de cada etapa:

| Coluna | Significado |
|---|---|
| **A Fazer** | Etapa ainda não iniciada |
| **Em Andamento** | Etapa sendo executada |
| **Concluído** | Etapa finalizada |
| **Atrasado** | Etapa que passou do prazo (o sistema também marca automaticamente) |

Cada cartão mostra: título da etapa, responsável e prazo (data de entrega).

- **Criar etapa:** clique em **+ Nova Etapa**, preencha título, datas de início/fim, responsável e, se essa etapa só pode começar depois de outra, selecione a "Etapa de dependência".
- **Mover etapa:** arraste o cartão de uma coluna para outra com o mouse.
- **Editar etapa:** clique no cartão para abrir o formulário de edição.
- **Excluir etapa:** clique no ícone 🗑️ no canto do cartão.

## Prazos automáticos

Se uma etapa atrasa, o sistema empurra automaticamente as datas de todas as etapas que dependem dela, na mesma quantidade de dias do atraso, e marca essas etapas como "Atrasado" também — assim o cronograma do projeto se ajusta sozinho. Etapas já concluídas nunca são alteradas.

## Notificações

O sino 🔔 no topo da tela mostra um contador de notificações não lidas. Você recebe um aviso quando:
- uma etapa sob sua responsabilidade está a até 3 dias do prazo;
- uma etapa sob sua responsabilidade está atrasada.

Clique em uma notificação para marcá-la como lida.

## Filtros

Dentro do quadro de um projeto, use os campos acima das colunas para filtrar as etapas visíveis por **status**, **responsável** ou **buscar por título**. Clique em "Limpar" para voltar a ver todas.

## Editando ou saindo do projeto

- **Editar projeto:** no Dashboard, clique no ícone ✏️ no card do projeto (somente o dono do projeto pode editar/excluir).
- **Sair da conta:** botão "Sair" no topo da tela.

---

## Roteiro de testes manuais

Use este roteiro para validar a aplicação de ponta a ponta após instalar/implantar o sistema.

1. **Registro e login**
   - [ ] Criar uma conta nova e confirmar redirecionamento para a tela de login
   - [ ] Tentar registrar o mesmo email novamente → deve ser rejeitado
   - [ ] Login com senha errada → deve ser rejeitado
   - [ ] Login correto → deve abrir o Dashboard

2. **Sessão**
   - [ ] Recarregar a página logado → deve continuar autenticado (sessão persiste)
   - [ ] Clicar em "Sair" → deve voltar à tela de login

3. **Projetos**
   - [ ] Criar um projeto informando nome, cliente e um email de membro (de uma conta já criada)
   - [ ] Editar o projeto e salvar
   - [ ] Com uma segunda conta (o membro convidado), confirmar que o projeto aparece na lista dele
   - [ ] Com uma terceira conta (sem relação com o projeto), confirmar que o projeto **não** aparece e que acessar a URL/API diretamente retorna acesso negado
   - [ ] Tentar excluir o projeto logado como o membro (não dono) → deve ser bloqueado
   - [ ] Excluir o projeto logado como o dono → deve funcionar

4. **Etapas e Kanban**
   - [ ] Criar 2–3 etapas com datas e responsáveis diferentes
   - [ ] Arrastar um cartão entre colunas e confirmar que o status é salvo (recarregar a página para validar)
   - [ ] Editar uma etapa (título, datas, responsável)
   - [ ] Excluir uma etapa

5. **Dependência de prazos**
   - [ ] Criar a etapa A com prazo já vencido (data no passado) e a etapa B, dependente de A, com prazo futuro
   - [ ] Recarregar o quadro (ou reabrir o projeto) → a etapa A deve virar "Atrasado" automaticamente e a etapa B deve ter suas datas empurradas e também ficar "Atrasado"
   - [ ] Repetir com uma etapa C, concluída, também dependente de A → C não deve ser alterada

6. **Notificações**
   - [ ] Criar uma etapa com prazo em até 3 dias e um responsável definido
   - [ ] Reabrir o quadro do projeto e verificar que o sino mostra uma notificação nova
   - [ ] Clicar na notificação e confirmar que ela é marcada como lida (contador diminui)

7. **Filtros**
   - [ ] Filtrar por status e confirmar que somente os cartões daquele status aparecem
   - [ ] Filtrar por responsável
   - [ ] Buscar por parte do título de uma etapa
   - [ ] Combinar dois filtros ao mesmo tempo
   - [ ] Clicar em "Limpar" e confirmar que todas as etapas voltam a aparecer

8. **Segurança**
   - [ ] Tentar acessar uma rota protegida da API sem token → deve retornar 401
   - [ ] Aguardar o access token expirar (ou simular) e confirmar que o frontend renova automaticamente via refresh token
   - [ ] Fazer logout e tentar reutilizar o refresh token antigo → deve ser rejeitado
