# ZEUS Privacy Intelligence V3 — requisitos consolidados

## Objetivo

Evoluir o ZEUS Privacy de uma aplicação local de auditoria para uma plataforma local-first de Privacy Intelligence, cobrindo o ciclo **descobrir, validar, correlacionar, classificar, documentar, solicitar remoção legítima, verificar novamente e monitorar**. O sistema não promete apagar a internet e não deve criar dados fictícios no modo operacional.

## Restrições operacionais

A execução continua dedicada ao Windows 11, com Python, FastAPI, React, TypeScript, Vite, SQLite e execução local em `127.0.0.1:8000` e `127.0.0.1:5173`. Não são exigidos Docker, WSL, Kubernetes, cloud ou banco remoto. CORS deve permanecer restrito ao localhost. Sem internet, o dashboard, clientes, cases, findings, evidências locais, relatórios, exports, backups e histórico devem continuar funcionando; internet deve ser necessária somente para discovery, APIs, monitoring e remoções oficiais.

## Núcleo funcional

A primeira entrega V3 deve acrescentar **Cases**, identidade composta, Source Catalog, Connector SDK, Discovery Engine, Evidence Engine, Risk Engine, Removal Engine, Monitoring Engine, Privacy Score, relatórios, logs e scripts Windows. A evolução posterior pode separar routers, repositories e engines em módulos próprios sem quebrar a API existente.

## Casos e identidades

Cada case possui identificador, cliente, título, descrição, status, prioridade, timestamps e timeline. Os status são `OPEN`, `IN_PROGRESS`, `MONITORING`, `RESOLVED` e `ARCHIVED`. Identidades aceitam `NAME`, `ALIAS`, `EMAIL`, `PHONE`, `USERNAME`, `DOMAIN`, `URL` e `PHOTO_REFERENCE`, com normalização, confiança e origem. A identidade nunca deve ser afirmada somente pelo nome.

## Source Catalog

O catálogo inicial contém 41 fontes reais em categorias de busca, breach, redes sociais, contas, publicação e consulta telefônica. Cada fonte deve ter capacidades próprias, domínio e URL oficial, capacidades de pesquisa/breach/perfil/remoção, estado de API, política de automação, requisitos de login/e-mail/telefone/verificação, tipos de dados, método de remoção, status e última verificação. Quando a informação não puder ser confirmada em fonte oficial, o valor deve ser `unknown` e o status `REQUIRES_REVIEW`. Nenhuma URL, API ou permissão deve ser inventada.

## Conectores e discovery

O SDK deve declarar nome, versão e capabilities e permitir `discover`, `verify`, `get_evidence`, `request_removal` e `check_removal_status`, mesmo que alguns métodos não estejam implementados. O primeiro conector real é Have I Been Pwned. A consulta de e-mail exige chave oficial em variável de ambiente; Pwned Passwords usa k-anonymity e nunca persiste senha, hash completo ou dump. A descoberta deve possuir limites, deduplicação, cache, logs, retry controlado e parada diante de login, CAPTCHA, 2FA, anti-bot ou verificação de identidade.

## Findings, evidências e correlação

Findings devem permitir status `NEW`, `REVIEWED`, `CONFIRMED`, `REMOVAL_AVAILABLE`, `REMOVAL_REQUESTED`, `REMOVED`, `PERSISTENT`, `FALSE_POSITIVE`, `NOT_REMOVABLE` e `ARCHIVED`. Evidências locais devem registrar URL, título, timestamp, caminho de screenshot/HTML, excerpt, metadados e SHA-256. A captura deve minimizar dados pessoais. A deduplicação deve agrupar ocorrências equivalentes. O Identity Graph deve conter nós e arestas com confiança, justificativa e contagem de evidências; coincidência nominal isolada não é suficiente. Exposure Chains devem mostrar cadeias como telefone → perfil público → nome → emprego → localização.

## Risco, score e monitoramento

O Risk Engine deve ser determinístico e explicável, com pesos configuráveis para telefone, e-mail, endereço, documento, credencial comprometida, dados financeiros e múltiplos identificadores correlacionados. A classificação é LOW, MODERATE, HIGH, VERY_HIGH ou CRITICAL. Privacy Score varia de 0 a 100, maior é melhor, e deve expor score atual, anterior, mudança e tendência. O painel deve separar superfícies Identity, Contact, Location, Social, Breach, Content e Accounts. Monitoramento deve suportar `ONE_TIME`, `DAILY`, `WEEKLY`, `MONTHLY`, comparando `NEW`, `PERSISTENT`, `REMOVED` e `CHANGED`, com detecção de regressão.

## Remoções, segurança e privacidade

O Removal Engine deve verificar capacidade, escolher o método oficial mais seguro, preparar, exigir confirmação humana, submeter somente quando suportado e verificar o resultado. Sem API/formulário oficial, o status deve ser `MANUAL_REQUIRED`. Nunca implementar bypass, evasão, exploração, credential stuffing, phishing, coleta de credenciais ou bases ilícitas. Logs não devem conter senha, token, cookie ou segredo. Clientes devem ser isolados por `client_id` e `case_id`; a exclusão completa exige confirmação dupla e remove dados relacionados, preservando somente o mínimo necessário no log de auditoria.

## Operação e qualidade

O instalador deve verificar Windows, Python, Node, dependências, Chromium, diretórios, database, migrations, seed de fontes e health check. O startup deve verificar ambiente, iniciar serviços, verificar portas e health e abrir o navegador. Devem existir backup, restore e health-check. Testes devem cobrir clientes, cases, normalização, graph, deduplicação, correlação, risco, score, sources, findings, evidence, removal, monitoring, reports, backup, segurança de entrada, path traversal, isolamento e plugins.

## Entrega incremental adotada

A implantação será feita sem prometer que todos os 80+ capítulos são implementados de uma vez. A primeira versão V3 entregará: cases e timeline; Source Catalog de 41 fontes; Connector SDK e HIBP; Evidence Engine com hash; Risk/Privacy Score; deduplicação e correlação determinísticas; endpoints e UI de gestão; health-check, backup/restore, migrations e testes. Recursos como Ollama, plugins com sandbox completo, automações recorrentes e Playwright de formulários serão opt-in e permanecerão inativos até haver configuração e confirmação explícitas.
