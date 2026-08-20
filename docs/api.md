# API REST do ZEUS Privacy V3

A API local utiliza o prefixo `/api` e escuta em `127.0.0.1:8000`. O acesso é local e as respostas são baseadas no SQLite do projeto.

| Grupo | Endpoints principais |
|---|---|
| Saúde | `GET /api/health`, `GET /api/health/deep` |
| Dashboard | `GET /api/dashboard` |
| Clientes | `GET/POST /api/clients`, `GET /api/clients/{id}`, `DELETE /api/clients/{id}` |
| Identidades | `GET/POST /api/clients/{id}/identities`, `DELETE /api/identities/{id}` |
| Cases | `GET /api/cases`, `POST /api/clients/{id}/cases`, `GET/PATCH /api/cases/{id}` |
| Fontes | `GET/POST /api/sources`, `POST /api/sources/seed`, `POST /api/sources/{id}/verify` |
| Auditorias | `GET/POST /api/scans`, `POST /api/monitoring/run` |
| Forense local | `POST /api/forensic/scan`, `GET /api/forensic/scans/{id}`, `GET /api/forensic/evidence/{finding_id}` |
| Findings | `GET /api/findings`, `PATCH /api/findings/{id}`, `PATCH /api/findings/{id}/review` |
| Relatório de candidatos | `GET /api/clients/{id}/candidate-report` — resultados públicos permanecem `REQUIRES_REVIEW` até a decisão `MINE`, `NOT_MINE` ou `UNSURE` |
| Evidências | `GET /api/findings/{id}/evidence`, `POST /api/evidence`, `POST /api/evidence/{id}/verify` |
| Graph/Risco | `GET /api/clients/{id}/identity-graph`, `GET/POST /api/clients/{id}/risk-score` |
| Correlação OSINT | `GET /api/clients/{id}/correlation` — agrupa achados por identificador normalizado e sinaliza domínios associados a mais de um identificador; sempre exige revisão humana |
| Score | `GET/POST /api/clients/{id}/privacy-score` |
| Remoções | `GET/POST /api/removals`, `PATCH /api/removals/{id}` — a criação exige `confirm=true`, decisão `MINE` e devolve somente uma URL oficial cadastrada; o status inicial é `PENDING_HUMAN_ACTION` |
| Relatórios | `GET /api/reports/client/{id}.pdf`, `GET /api/export/findings.csv`, `GET /api/export/findings.json` |
| Logs | `GET /api/logs` |

## Integração HIBP

`POST /api/connectors/hibp/check-email` recebe `client_id` e `identity_id`. O identificador precisa ser do tipo `EMAIL`, a fonte HIBP precisa existir no catálogo e `HIBP_API_KEY` precisa estar configurada fora do banco. A resposta contém apenas nome, domínio, data, classes de dados e flags oficiais do breach. Ausência de chave retorna `503`; falha da API retorna `502`.

## Controle de ações externas

O backend não executa login, não contorna CAPTCHA, anti-bot, 2FA ou verificação de identidade e não inventa URLs de remoção. Uma fonte sem template oficial retorna aviso de ação manual. O relatório de candidatos é uma etapa de confirmação humana: a cliente deve marcar cada resultado como `MINE`, `NOT_MINE` ou `UNSURE`; somente `MINE` pode abrir um procedimento oficial, que permanece pendente de ação humana. Cada auditoria pode ser vinculada a um Case e a findings preservam cliente, fonte, identidade, scan e timestamp. O payload de cada finding inclui `confidence_explanation`, com fatores observados, score operacional e interpretação; esse score não é uma confirmação de identidade.

## SpiderFoot local e política forense

`POST /api/forensic/scan` aceita `client_id`, `identity_id`, `target`, `case_id` opcional, `scan_type=PASSIVE_PUBLIC` e `confirm_authorized=true`. O `target` deve corresponder exatamente a um identificador já cadastrado para a cliente. O backend converte o identificador para o formato aceito pelo SpiderFoot, recusa tipos não permitidos e não aceita uma URL, nome ou número informado fora desse escopo autorizado.

O adaptador acessa somente `http://127.0.0.1:5001` e não oferece um caso de uso amplo do SpiderFoot. A allowlist atual usa `sfp_gravatar` para e-mail, `sfp_emailformat` para domínio e `sfp_github` para nome de usuário. Telefones são reconhecidos pela política, mas não iniciam coleta até que exista módulo público, sem credenciais e aprovado explicitamente. Não há login, CAPTCHA, 2FA, proxy, Tor, dark web, exploração ou varredura ativa.

`GET /api/forensic/scans/{id}` atualiza o status local e, ao término, registra apenas candidatos `REQUIRES_REVIEW`. `GET /api/forensic/evidence/{finding_id}` devolve a cadeia de custódia mínima: SHA-256, módulo, URL pública quando presente, horário observado, hash do evento e explicação de confiança. O conteúdo bruto retornado pelo SpiderFoot não é persistido pelo ZEUS; a origem SpiderFoot Local não possui URL própria de remoção.

## Busca reversa visual autorizada

`POST /api/clients/{client_id}/image-assets` recebe `multipart/form-data` com `file`, `consent_confirmed=true` e `case_id` opcional. Aceita JPEG, PNG e WebP até o limite definido por `ZEUS_IMAGE_MAX_BYTES`. O backend remove metadados EXIF, calcula SHA-256 e grava o arquivo somente em `data/images`; a imagem não é incluída em logs nem em relatórios públicos. A retenção padrão é de 30 dias e pode ser ajustada por `ZEUS_IMAGE_RETENTION_DAYS`.

`POST /api/image-assets/{asset_id}/search` recebe JSON com `source_ids` e `confirm_public_search=true`. O único adaptador automático atual é `google-cloud-vision-web`, por meio da API oficial Google Cloud Vision Web Detection, configurada com `GOOGLE_VISION_API_KEY` ou `GOOGLE_VISION_ACCESS_TOKEN`. Cada retorno vira um finding `IMAGE_SEARCH` com `REQUIRES_REVIEW`; o resultado não confirma identidade.

Google Lens, PimEyes e ClientsOSINT aparecem no catálogo como fontes `MANUAL` ou `REQUIRES_REVIEW`. O ZEUS não faz scraping, login automatizado, engenharia reversa, coleta de CAPTCHA, 2FA ou uso de endpoints privados. A tela informa quando uma fonte exige procedimento manual. A revisão humana usa os mesmos estados `MINE`, `NOT_MINE` e `UNSURE`; correspondências visuais de uma fonte de busca não podem abrir diretamente uma remoção do conteúdo externo sem URL oficial da página original.

`GET /api/clients/{client_id}/image-assets`, `GET /api/image-assets/{asset_id}/searches` e `GET /api/image-assets/{asset_id}/findings` retornam apenas metadados operacionais e candidatos para conferência. Excluir a cliente remove também os arquivos de imagem locais associados.

## Corpus local de imagens e similaridade

`POST /api/clients/{client_id}/image-assets` aceita os campos multipart `file`, `consent_confirmed=true`, `corpus_role=QUERY|REFERENCE`, `source_url` opcional e `source_title` opcional. A API remove metadados EXIF, grava o arquivo localmente e calcula SHA-256, pHash, dHash, wHash e colorhash. O papel `REFERENCE` deve ser usado somente para imagem pública ou evidência que o operador está autorizado a manter.

`GET /api/image-assets/{asset_id}/local-matches?limit=20` compara os hashes do ativo contra outros ativos autorizados da mesma cliente no SQLite. A resposta contém distâncias e percentual de similaridade técnica, mas nunca afirma identidade. Cada correspondência permanece sujeita à revisão humana.

O índice local não pesquisa a web. Para referências externas, continuam disponíveis os adaptadores oficiais já catalogados, como Google Cloud Vision Web Detection, com confirmação pública explícita. Perfis privados, login, CAPTCHA, 2FA e automação de exclusão permanecem bloqueados.

### Correlação local explicável

`GET /api/clients/{client_id}/correlation` retorna grupos de achados que compartilham um identificador normalizado e `cross_identifier_domains` quando um domínio aparece com identificadores diferentes. Achados de breach são excluídos dessa correlação de perfis. O resultado é uma fila de priorização: não faz reconhecimento facial, não presume que identificadores pertençam à mesma pessoa e não dispara remoção.

### Score multimodal local

A comparação em `GET /api/image-assets/{asset_id}/local-matches` combina duplicata SHA-256, hashes perceptuais globais, seis regiões da imagem, diferenças de contorno e distribuição de cor. A resposta inclui `classification`, `similarity_percent`, `region_similarity`, `distances` e `score_breakdown` para que o operador possa entender por que um ativo foi priorizado.

As classes são `EXACT_DUPLICATE`, `HIGH_TECHNICAL_SIMILARITY`, `POSSIBLE_SIMILARITY` e `LOW_SIMILARITY`. Elas representam somente semelhança técnica entre arquivos autorizados. Não são identificação facial, não provam titularidade e não iniciam remoção. Embeddings OpenCLIP/CLIP permanecem extensão opcional e não fazem parte da instalação padrão nem são baixados silenciosamente.
