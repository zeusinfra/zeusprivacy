# ZEUS Privacy Intelligence V3

O **ZEUS Privacy Intelligence V3** é uma plataforma **local-first** para auditoria de presença digital, organização de evidências e apoio a solicitações legítimas de privacidade. Ela foi projetada para operação em **Windows 11**, mantém a API e a interface em loopback e parte de uma base vazia: não cria clientes, exposições ou resultados de demonstração.

> O ZEUS organiza a investigação e reduz trabalho repetitivo, mas **não confirma identidade automaticamente**, não remove dados sem participação humana e não contorna login, CAPTCHA, 2FA, anti-bot ou verificação de identidade.

## Capacidades e limites

| Capacidade | Como o ZEUS opera |
|---|---|
| Descoberta autorizada | Usa identificadores cadastrados e fontes públicas/oficiais previamente classificadas. |
| Correlação e risco | Agrupa sinais de forma conservadora e mostra fatores explicáveis; um nome coincidente não prova titularidade. |
| Evidência | Guarda metadados mínimos, hash SHA-256, URL de origem quando aplicável e horário observado. |
| Remoção | Registra o pedido e abre somente procedimentos oficiais documentados após dupla confirmação humana. |
| Busca visual | Compara imagens locais por hash perceptual; buscas públicas exigem confirmação explícita. Embeddings são opcionais. |
| Camada forense | Integra SpiderFoot local com allowlist de módulos passivos; todo resultado entra como `REQUIRES_REVIEW`. |
| Mobile | Opera pela API local em USB/ADB ou emulador, com PIN local e biometria opcional. |

O sistema **não** realiza credential stuffing, phishing, exploração, automação de login, bypass de CAPTCHA/2FA, proxy rotativo, Tor, coleta em dark web ou remoção automática. Fontes sem API ou procedimento oficial confirmado permanecem manuais ou em revisão.

## Arquitetura

O fluxo preserva a separação entre dados do caso, conectores externos permitidos e ações humanas. A API é o único orquestrador das integrações e aceita conexões locais.

```mermaid
flowchart TD
    O[Operador autorizado] --> W[Interface React/Vite\n127.0.0.1:5173]
    M[ZEUS Privacy Mobile\nUSB/ADB ou emulador] --> A
    W --> A[FastAPI · 127.0.0.1:8000]

    A --> C[Clientes, cases e identificadores\nautorizados]
    A --> D[(SQLite local)]
    A --> E[Evidence Engine\nSHA-256 e metadados mínimos]
    A --> R[Risk e Correlation Engine\nexplicáveis]
    A --> P[PDF · CSV · JSON]

    A --> S[Catálogo de fontes e Connector SDK]
    S --> F[APIs oficiais e fontes públicas\nexplicitamente permitidas]
    S --> H[Fontes manuais\nação humana]

    A --> SF[SpiderFoot local\n127.0.0.1:5001]
    SF --> A
    A --> Q[Revisão humana\nREQUIRES_REVIEW]
    Q --> X[Canal oficial de remoção\nou monitoramento]

    classDef local fill:#10233d,stroke:#6f9bff,color:#eef4ff;
    classDef external fill:#272518,stroke:#d6b35b,color:#fff5d2;
    class A,D,E,R,P,C,W,M,SF local;
    class F,H,X external;
```

### Ciclo operacional

```mermaid
flowchart LR
    A[1. Autorizar escopo] --> B[2. Descobrir]
    B --> C[3. Validar fonte]
    C --> D[4. Correlacionar]
    D --> E[5. Classificar risco]
    E --> F[6. Documentar evidência]
    F --> G[7. Revisão da titular]
    G --> H[8. Solicitar remoção oficial]
    H --> I[9. Verificar e monitorar]
```

## Requisitos

| Item | Versão ou uso |
|---|---|
| Sistema operacional | Windows 11. |
| Python | 3.12 ou superior, disponível no `PATH`. |
| Node.js | 20 LTS ou superior, com npm. |
| Navegador | Chromium é instalado pelo Playwright durante a instalação. |
| Docker Desktop | Opcional e usado **somente** para SpiderFoot local; não é necessário para o núcleo do ZEUS. |
| Espaço local | Necessário para SQLite, evidências, relatórios, exports e backups do próprio operador. |

## Instalação no Windows 11

Clone o repositório e abra o PowerShell na pasta do projeto:

```powershell
git clone https://github.com/zeusinfra/zeusprivacy.git
cd zeusprivacy
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install.ps1
```

O instalador cria o ambiente virtual em `.venv`, instala dependências Python e Node.js, instala o Chromium do Playwright, cria as pastas de dados locais, executa `alembic upgrade head`, prepara o catálogo de fontes e roda a checagem inicial.

### Iniciar e encerrar

```powershell
# Iniciar API e interface
.\scripts\start.ps1

# Validar uma instância em execução
.\scripts\health-check.ps1

# Encerrar os serviços do ZEUS
.\scripts\stop.ps1
```

A API usa `http://127.0.0.1:8000` e a interface usa `http://127.0.0.1:5173`. Não configure a API para LAN ou internet. O arquivo de dados padrão é `data\database\zeus_privacy.db` e não deve ser versionado nem compartilhado junto ao código.

## Configuração

Copie o modelo de ambiente e preencha somente integrações que você está autorizado a usar:

```powershell
Copy-Item .env.example .env
notepad .env
```

| Variável | Finalidade | Obrigatória |
|---|---|---|
| `ZEUS_HOST` | Endereço de escuta local; mantenha `127.0.0.1`. | Sim |
| `ZEUS_API_PORT` | Porta da API FastAPI. | Sim |
| `ZEUS_FRONTEND_PORT` | Porta da interface Vite. | Sim |
| `ZEUS_DATABASE_PATH` | Caminho do SQLite local. | Sim |
| `HIBP_API_KEY` | Consulta oficial opcional de metadados de breaches. | Não |
| `GITHUB_TOKEN` | Amplia limites de recursos públicos do GitHub; não acessa dados privados. | Não |
| `YOUTUBE_API_KEY` | Integração oficial com YouTube Data API. | Não |
| `X_BEARER_TOKEN` | Integração oficial opcional com X. | Não |
| `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` | OAuth oficial do Reddit. | Não |
| `GOOGLE_VISION_API_KEY`, `GOOGLE_VISION_ACCESS_TOKEN` | Busca visual oficial opcional. | Não |

> Nunca adicione `.env`, tokens, cookies, senhas, chaves privadas, banco SQLite, evidências ou relatórios ao Git. O repositório já possui regras de exclusão para esses arquivos.

### SpiderFoot local opcional

O núcleo do ZEUS funciona sem Docker. Para ativar somente a camada forense local, instale Docker Desktop e execute:

```powershell
.\scripts\start-forensic-services.ps1 -Rebuild
```

O serviço é exposto apenas em `127.0.0.1:5001`. Para encerrar:

```powershell
.\scripts\stop-forensic-services.ps1
```

O ZEUS recebe resultados do SpiderFoot como candidatos em revisão, retém somente metadados necessários e bloqueia módulos ou práticas que exijam credenciais, login automatizado, CAPTCHA/2FA bypass, Tor, proxy rotativo, dark web ou varredura ativa. O OpenCTI está preparado apenas como integração futura; não é iniciado nesta configuração local.

## Primeiro caso real

Cadastre uma cliente com a autorização e finalidade adequadas. Inclua somente identificadores fornecidos ou confirmados pela titular, crie um case e selecione fontes compatíveis. Execute a auditoria, verifique os candidatos, registre a decisão da titular e apenas então abra o canal oficial de remoção quando existir.

| Etapa | Resultado esperado |
|---|---|
| Cliente e identificadores | Dados normalizados, limitados ao escopo autorizado. |
| Case | Objetivo, prioridade e timeline rastreáveis. |
| Auditoria | Achados de fontes permitidas; fontes manuais não são automatizadas. |
| Revisão | A titular marca `MINE`, `NOT_MINE` ou `UNSURE`. |
| Remoção | Solicitação documentada e procedimento oficial aberto com ação humana. |
| Verificação | Novo ciclo ou monitoramento confirma persistência ou remoção. |

## Testes e build

No Windows, o wrapper isolado do backend evita tocar no banco operacional:

```powershell
.\scripts\run_tests_isolated.ps1

cd frontend
npm test
npm run build
```

No GitHub, o workflow [ZEUS CI](.github/workflows/ci.yml) executa em `push`, pull requests para `main` e acionamento manual. Ele roda `pytest` isoladamente no backend e `npm test` seguido de `npm run build` no frontend.

## Endpoints locais principais

| Endpoint | Descrição |
|---|---|
| `GET /api/health` | Verificação básica do ZEUS local. |
| `GET /api/health/deep` | Estado de banco, filesystem, browser, conectores e storage. |
| `POST /api/scans` | Executa uma auditoria com identificadores e fontes autorizadas. |
| `GET /api/clients/{id}/correlation` | Correlação conservadora e explicação de confiança. |
| `POST /api/forensic/scan` | Inicia fluxo SpiderFoot passivo e autorizado. |
| `GET /api/forensic/scans/{id}` | Consulta estado da varredura forense local. |
| `GET /api/forensic/evidence/{finding_id}` | Obtém metadados de cadeia de evidência do achado. |
| `GET /api/cases/{id}/report` | Gera relatório PDF local do case. |

## Estrutura do repositório

```text
backend/                  API FastAPI, modelos, scanners, conectores e testes
frontend/                 Interface React/Vite e testes unitários
infra/spiderfoot/         Contêiner e política forense local isolada
data/                     Dados operacionais locais (ignorado pelo Git)
docs/                     Arquitetura, operação, segurança e notas de pesquisa
scripts/                  Instalação, operação, backup e manutenção no Windows
.github/workflows/        Automação de testes e build no GitHub Actions
```

## Backup, retenção e exclusão

Use `scripts\backup.ps1` para criar backups operacionais e `scripts\restore.ps1` para restaurá-los em ambiente controlado. Backups não devem incluir segredos. A exclusão de cliente requer confirmação dupla e remove os dados associados. Defina a retenção de evidências de acordo com finalidade, necessidade e obrigações aplicáveis.

## Privacidade e uso responsável

O operador é responsável por confirmar base legal, escopo, transparência, autorização e necessidade de cada auditoria. O ZEUS armazena apenas o necessário para o trabalho local; HIBP, quando configurado, mantém somente metadados de breach, nunca senhas, dumps ou hashes completos.

Consulte também [a arquitetura técnica](docs/architecture.md), [a arquitetura forense local](docs/forensic_local_architecture.md), [o guia de instalação](docs/installation.md), [a assinatura de pacotes Windows](docs/release_signing.md) e [as notas da versão v3.0.0](docs/releases/v3.0.0.md).

## Licença

Consulte [LICENSE](LICENSE).
