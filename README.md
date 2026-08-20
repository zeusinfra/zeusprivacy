# ZEUS Privacy

Plataforma local-first de auditoria, monitoramento e apoio a solicitações legítimas de remoção de dados pessoais. O projeto foi desenhado para **Windows 11**, sem Docker, WSL obrigatório, servidor externo ou banco em nuvem.

> O ZEUS Privacy identifica exposições públicas, organiza evidências e acompanha fluxos oficiais de remoção. Ele não promete apagar todos os dados da internet e não contorna CAPTCHA, login, 2FA ou verificações humanas.

## Requisitos

Windows 11, Python 3.12+, Node.js 20+, npm e Chromium. O banco é SQLite em `data/database/zeus_privacy.db`. A API escuta somente em `127.0.0.1:8000` e o frontend em `127.0.0.1:5173`.

## Instalação

Abra o PowerShell na raiz do projeto e execute:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install.ps1
```

O instalador cria `.venv`, instala as dependências Python e npm, instala o Chromium do Playwright, cria o SQLite e os diretórios locais.

## Execução

```powershell
.\scripts\start.ps1
```

O navegador padrão será aberto automaticamente. Para encerrar:

```powershell
.\scripts\stop.ps1
```

## Inicialização real

Na primeira inicialização, o sistema cria somente as tabelas SQLite e permanece vazio. Não há cliente, fonte, auditoria ou exposição pré-cadastrados. Todos os registros devem ser inseridos pelo operador com autorização e finalidade definida.

## Fluxos implementados

A versão funcional inclui dashboard com Privacy Score, CRUD de clientes, identidades com normalização, cadastro de fontes reais, templates oficiais de pesquisa, auditorias com consultas HTTP configuradas pelo operador, exposições com risco e status, solicitações de remoção com confirmação, monitoramento, logs internos, relatório PDF, exportação CSV/JSON, política de tratamento de dados, limitações da auditoria, exclusão permanente, backup e scripts PowerShell.

O scanner não fabrica resultados. Uma fonte sem template de pesquisa é marcada como ação manual; uma fonte configurada consulta a URL fornecida pelo operador, registra somente resultados retornados pela fonte e apresenta avisos em caso de falha. URLs de remoção não são inventadas e devem vir de documentação oficial verificada. A automação precisa interromper diante de CAPTCHA, login, 2FA ou verificação humana.

## Testes

Backend:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests
```

Frontend:

```powershell
cd frontend
npm test
```

## Estrutura

`backend/app` contém a API, modelos, validação e serviços de privacidade. `frontend/src` contém a interface React. `data` guarda exclusivamente artefatos locais. `scripts` contém os comandos Windows 11. `docs` contém decisões e notas operacionais.

## Privacidade e LGPD

Use somente os dados necessários para a finalidade autorizada. Não armazene senhas, cookies, tokens ou segredos. O cliente pode ser excluído permanentemente pela interface. O operador permanece responsável por verificar base legal, finalidade, transparência, retenção e legitimidade de cada ação.

## ZEUS Privacy Intelligence V3

A versão V3 adiciona a camada de gestão de **Cases**, timeline operacional, Source Catalog de 41 fontes, Connector SDK, integração real opcional com Have I Been Pwned, Evidence Engine local com SHA-256, Identity Graph determinístico, Risk Engine explicável, Privacy Score com histórico, monitoramento one-time e health-check aprofundado.

O fluxo operacional é: **cliente → Case → identidades autorizadas → fontes verificadas → auditoria → findings → evidência → correlação → risco → score → remoção oficial/manual → verificação → monitoramento**. A instalação começa sem clientes e sem resultados fictícios; o seed inicial insere somente metadados do catálogo de fontes.

### Migrations e catálogo

Depois de instalar as dependências, o instalador executa `alembic upgrade head` e `scripts/seed_sources.py`. Para atualizar manualmente um ambiente existente, execute:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe scripts\seed_sources.py
```

O catálogo marca como `REQUIRES_REVIEW` qualquer fonte cuja API, automação ou procedimento de remoção não tenha sido confirmado. Não são inventadas URLs. A chave `HIBP_API_KEY`, quando necessária, deve permanecer fora do banco e ser fornecida por variável de ambiente ou pelo mecanismo seguro de credenciais do Windows.

### Endpoints V3 principais

| Endpoint | Finalidade |
|---|---|
| `GET /api/health/deep` | Verificar database, filesystem, browser, connectors, IA e storage |
| `GET/POST /api/cases` | Listar cases ou criar pela rota `/api/clients/{id}/cases` |
| `GET /api/cases/{id}` | Obter Case e timeline |
| `GET /api/clients/{id}/identity-graph` | Gerar grafo determinístico de identidades e findings |
| `POST/GET /api/clients/{id}/risk-score` | Calcular e consultar risco explicável |
| `POST/GET /api/clients/{id}/privacy-score` | Criar e consultar snapshots de Privacy Score |
| `POST /api/evidence` | Armazenar evidência local mínima e SHA-256 |
| `POST /api/evidence/{id}/verify` | Verificar integridade do arquivo local |
| `POST /api/connectors/hibp/check-email` | Consultar metadados reais HIBP com chave oficial |
| `POST /api/monitoring/run` | Executar ciclo one-time e retornar comparação básica |

### Operação Windows

O fluxo recomendado é `scripts\install.ps1`, depois `scripts\start.ps1`. Para validar a instalação use `scripts\health-check.ps1`. Os comandos `backup.ps1` e `restore.ps1` preservam o banco, as evidências, os relatórios, os exports e os logs sem incluir segredos desnecessários.

### Limitações de segurança

O sistema funciona apenas para auditorias autorizadas, dados públicos ou fornecidos pelo titular e solicitações legítimas de privacidade. Login, CAPTCHA, 2FA, anti-bot e verificação de identidade interrompem a automação e exigem ação manual. A integração HIBP armazena somente metadados de breach; nunca são persistidos senhas, dumps ou hashes completos.
