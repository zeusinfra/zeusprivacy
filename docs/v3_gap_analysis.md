# Análise de lacunas V3

| Área | Estado atual | Lacuna principal | Entrega desta implantação |
|---|---|---|---|
| Clientes e identidades | CRUD local e normalização já funcionais | Não há cases, timeline nem confiança/origem completos | Adicionar Case, timeline e campos complementares de identidade |
| Source Catalog | Catálogo declarativo de 41 fontes, CRUD, filtros, seed e verificação básica | UI/API ainda precisam expor o modelo completo e seed no instalador | Integrar seed controlado, detalhes, saúde e documentação |
| Connector SDK | HIBP isolado e scanner HTTP configurável | Falta contrato único de capabilities e resultado | Criar protocolo base e adaptar HIBP/discovery |
| Discovery | Consulta HTTP configurada e sem resultados fictícios | Faltam limites, cache, retry e modo por intensidade | Adicionar tarefas de scan, limites e deduplicação básica |
| Findings | Achados persistidos com risco/status | Não há ocorrências agregadas, evidências ou case_id | Adicionar Evidence, occurrences e vínculo opcional a case |
| Evidence | Inexistente | Não há captura local, hash nem verificação de integridade | Criar registro local e SHA-256 para arquivos existentes |
| Identity Graph | Inexistente | Não há nós, arestas ou justificativa de correlação | Criar graph determinístico baseado em identificadores compartilhados |
| Risk Engine | Score simples por achados | Não há pesos explicáveis e categorias de attack surface | Criar cálculo determinístico e explicações |
| Privacy Score | Score básico de exposições | Não há histórico, anterior, mudança ou tendência | Criar snapshots e endpoint de evolução |
| Removal Engine | Solicitação manual básica | Não há workflow oficial preparado, eventos e verificação | Expandir estados, eventos e método oficial/manual |
| Monitoring | Histórico de scans sem jobs | Não há schedules e regressão formal | Criar jobs/run snapshots de forma opt-in |
| Relatórios | PDF, CSV e JSON básicos | Falta conteúdo V3 completo e exportação por case | Expandir relatório e filtros progressivamente |
| Segurança | Localhost, CORS, logs mínimos e confirmação manual | Backup criptografado, restore, auth local e plugin sandbox ausentes | Implementar health/backup/restore e deixar autenticação/plugins opt-in |
| Operação Windows | install/start/stop/backup/reset/update | Sem restore, health-check, migrations e seed de fontes | Completar scripts e validações de implantação |

## Decisão de escopo

A entrega não vai simular recursos críticos com mocks permanentes. O modo operacional permanecerá vazio até o operador cadastrar clientes e casos. O catálogo inicial é composto por fontes reais conservadoras, mas fontes sem API ou política confirmada continuam `REQUIRES_REVIEW` e não serão tratadas como automatizáveis.

A implantação da V3 seguirá uma evolução incremental: primeiro persistência e contratos de dados; depois motores determinísticos e evidências; em seguida UI, relatórios e operação. Integração local com Ollama, automação Playwright de formulários, autenticação local e plugins serão disponibilizadas como extensões opt-in, porque exigem configuração, credenciais ou decisões de segurança que não devem ser ativadas silenciosamente.
