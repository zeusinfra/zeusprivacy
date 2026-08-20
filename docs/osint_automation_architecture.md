# OSINT público e automação assistida no ZEUS

## 1. O que as ferramentas OSINT realmente fazem

Ferramentas OSINT não possuem uma “visão geral” de todas as redes sociais ou aplicativos de relacionamento. Elas combinam fontes que já são públicas ou que oferecem uma API documentada, normalizam identificadores, coletam referências, relacionam entidades e preservam evidências. O resultado é uma **lista de candidatos**, não uma prova automática de que determinado perfil pertence à pessoa investigada.

O fluxo típico começa com a normalização de entradas autorizadas: nome, username, e-mail, telefone, domínio, URL ou identificadores fornecidos pela titular. Em seguida, o sistema expande consultas de forma controlada, consulta adaptadores de fonte e transforma cada resposta em um registro canônico contendo fonte, URL, título, trecho, timestamp, método de coleta e confiança técnica. A Google Custom Search JSON API, por exemplo, retorna resultados web ou de imagens em JSON, mas está fechada para novos clientes e tem descontinuação prevista para 1º de janeiro de 2027 [1]. A documentação do Bing descreve uma API oficial de busca web, cuja oferta está em migração para Bing Search Services [2].

A etapa seguinte é a correlação. O sistema pode reconhecer que dois resultados usam o mesmo username, apontam para a mesma URL, compartilham um domínio ou aparecem associados a um identificador autorizado. Isso ajuda a priorizar a revisão, mas **não deve converter similaridade em identidade**. Nome comum, fotografia parecida, cidade semelhante e username igual podem pertencer a pessoas diferentes.

Ferramentas como SpiderFoot automatizam módulos e correlações sobre e-mails, telefones, usernames e nomes, com exportação e banco local [4]. Maltego trabalha com entidades, transformações, provedores de dados e grafos para investigação [5]. Hunchly tem um papel diferente: captura URL, timestamp, hash e página visitada para preservar evidência e trilha de auditoria [6]. Nenhuma dessas ferramentas transforma um perfil interno e autenticado de um aplicativo de relacionamento em dado público autorizado.

## 2. Por que sites de relacionamento são diferentes

Tinder, Bumble, Hinge e serviços semelhantes controlam a descoberta dentro do aplicativo ou de áreas autenticadas. As políticas e termos oficiais definem as condições de acesso, retenção e exclusão; por exemplo, Tinder publica termos e política de privacidade próprios [7] [8], Bumble publica política e termos próprios [9] [10], e Hinge oferece um canal específico para solicitações de privacidade [11].

Isso gera quatro categorias operacionais distintas:

| Categoria | O ZEUS pode fazer | O ZEUS não deve fazer |
|---|---|---|
| Página pública indexada | Consultar por API de busca oficial, registrar URL e permitir revisão | Concluir que a página pertence à titular apenas por nome ou username |
| API oficial documentada | Usar escopo, credencial e quota autorizados | Usar endpoint privado, engenharia reversa ou token de outra pessoa |
| Área autenticada da plataforma | Abrir o canal oficial para a titular executar a ação | Fazer login, ler códigos, armazenar senha, contornar CAPTCHA ou 2FA |
| Plataforma sem API pública validada | Registrar como `MANUAL` ou `REQUIRES_REVIEW` | Fazer scraping, automação de navegador em massa ou enumerar perfis internos |

A ausência de um resultado público **não prova que a conta não existe**. Ela apenas significa que a conta não foi encontrada nas fontes e no escopo permitidos. A confirmação de uma conta não indexada precisa ocorrer dentro do procedimento oficial da própria plataforma, com participação da titular.

## 3. Opções de arquitetura

A camada de automação assistida pode ser organizada de pelo menos três formas. A escolha deve considerar o requisito do ZEUS de Windows 11, localhost, SQLite, ausência de cloud e controle humano.

| Abordagem | Trade-offs | Custo | Complexidade de configuração |
|---|---|---|---|
| **ZEUS local-first, com APIs oficiais e navegador conduzido pela titular** | Mantém dados e relatórios no Windows; oferece rastreabilidade completa. Não descobre perfis internos de aplicativos fechados. | Baixo além das chaves opcionais de APIs | Média |
| **ZEUS + captura local de evidências, usando Hunchly ou mecanismo equivalente** | Melhora preservação de URL, timestamp, hash e captura; adiciona outro produto, política de retenção e possível custo. Não aumenta legitimamente o acesso a perfis fechados. | Gratuito ou conforme licença do capturador | Média |
| **Plataforma OSINT agregadora, como SpiderFoot ou Maltego, integrada apenas como fonte auxiliar** | Aumenta cobertura e correlação, mas cria dependência de provedores, regras de uso, custos, possível transferência de dados e risco de falsos positivos. | Variável por edição, provedor e quota | Alta |

Para o cenário atual, a primeira abordagem é a mais compatível com o desenho do ZEUS. A segunda pode ser adicionada apenas para preservação de evidências públicas. A terceira deve ser tratada como uma fonte externa opcional, nunca como autoridade de identidade ou mecanismo de exclusão.

## 4. Camadas recomendadas para o ZEUS

### 4.1 Autorização e escopo

Cada operação deve começar com um `Case` que registre a titular, finalidade, identificadores autorizados, fontes permitidas, período, operador e data de autorização. O sistema deve impedir uma consulta quando o identificador não estiver vinculado ao caso ou quando a fonte estiver fora da allowlist.

A autorização deve ser separada da decisão sobre cada candidato. Autorizar a busca por “Pandora” não confirma nenhum perfil encontrado. Para exclusão, o ZEUS deve exigir duas ações distintas: a cliente marca o candidato como `MINE`, e o operador confirma que deseja abrir o procedimento oficial. A solicitação externa permanece pendente de ação humana.

### 4.2 Cofre local de identificadores

Os valores devem ser normalizados para comparação, mas a interface deve mascará-los em relatórios compartilháveis. Logs não podem conter e-mails completos, telefones completos, tokens, cookies, senhas ou códigos de recuperação. Para uma evolução de segurança no Windows, os campos sensíveis podem ser protegidos com DPAPI ou credencial local do operador, mantendo no SQLite apenas o mínimo necessário para o fluxo.

### 4.3 Adaptadores de fontes

Cada fonte deve declarar capacidade, documentação, método, autenticação, quota, risco e condição de parada. Uma configuração recomendada é:

| Estado da fonte | Uso |
|---|---|
| `ACTIVE` | API oficial ou método público validado, com limites conhecidos |
| `REQUIRES_CONFIGURATION` | API oficial existe, mas falta chave, quota ou consentimento |
| `REQUIRES_REVIEW` | Há documentação parcial ou o método ainda precisa de validação |
| `MANUAL` | A plataforma exige uso humano ou não possui API pública adequada |
| `DISABLED` | Fonte bloqueada por risco, mudança de termos ou falha de verificação |

O adaptador deve retornar um objeto neutro, como `SearchHit`, com URL canônica, título, descrição, fonte, timestamp e confiança técnica. Deve rejeitar links do próprio mecanismo de busca, redirecionamentos, páginas de termos e itens de navegação. O ZEUS não deve substituir uma API oficial por scraping de HTML quando a fonte oferece uma interface documentada.

### 4.4 Fila de descoberta

Uma auditoria deve ser um job local persistido com `scan_id`, identidade, fontes, início, término, quota usada, avisos e erros. O job deve aplicar rate limit, backoff, limite de resultados e deduplicação. Deve parar imediatamente ao encontrar login, CAPTCHA, 2FA, consentimento obrigatório, bloqueio anti-bot ou solicitação de verificação de identidade.

O resultado da coleta deve ser uma observação técnica. O sistema pode calcular confiança de correspondência usando sinais explicáveis, mas deve mostrar os sinais e manter a decisão como humana. Um score alto de URL ou username não significa “perfil confirmado”.

### 4.5 Registro de candidatos e revisão

O finding candidato deve ser imutável como observação original e receber campos separados para revisão:

| Campo | Finalidade |
|---|---|
| `source_id` e `source_name` | Identificar a origem sem ambiguidade |
| `url` e `canonical_url` | Permitir conferência pública e deduplicação |
| `query_fingerprint` | Registrar qual identificador foi usado sem exibi-lo em logs |
| `confidence` | Medir apenas confiança técnica da correspondência |
| `status` | Controlar o ciclo técnico do finding |
| `review_decision` | `MINE`, `NOT_MINE` ou `UNSURE` |
| `review_note` e `reviewed_at` | Registrar justificativa e momento da decisão |
| `evidence_id` | Associar captura, hash e metadados mínimos |

A interface deve mostrar fonte, título, URL, data, confiança e evidência; deve mascarar o identificador usado. A cliente deve poder abrir o resultado público, marcar a decisão e voltar ao relatório sem que o sistema faça qualquer ação na plataforma externa.

### 4.6 Orquestração de remoção

A remoção deve ser uma máquina de estados explícita:

```text
DISCOVERED
   |
   v
REQUIRES_REVIEW --NOT_MINE--> FALSE_POSITIVE
   |\
   | UNSURE
   v
MINE --sem URL oficial--> MANUAL_REQUIRED
   |
   v
PENDING_HUMAN_ACTION --> IN_PROGRESS --> COMPLETED
          |
          +--> REJECTED
```

`PENDING_HUMAN_ACTION` significa que a solicitação foi registrada e que o canal oficial foi localizado. Não significa que o site recebeu ou executou a solicitação. O ZEUS pode abrir o link oficial e mostrar instruções; o envio do formulário, login, verificação de titularidade e conclusão devem ocorrer pela cliente ou pelo operador sob ação visível e autorizada.

### 4.7 Evidência e auditoria

Para cada página pública revisada, o sistema pode salvar URL, timestamp UTC, hash do conteúdo, título, trecho mínimo e captura redigida. O conteúdo deve ser minimizado e sujeito a retenção configurável. A trilha de auditoria deve registrar quem iniciou a busca, quais fontes foram usadas, quais resultados foram revisados, qual decisão foi tomada e quando o canal oficial foi aberto.

## 5. API interna sugerida

A camada de interface pode usar contratos locais como os seguintes:

| Endpoint | Regra |
|---|---|
| `POST /api/clients/{id}/discovery` | Só aceita fontes allowlisted e identificadores vinculados ao case |
| `GET /api/clients/{id}/candidate-report` | Retorna candidatos não-BREACH, status e decisão humana |
| `PATCH /api/findings/{id}/review` | Aceita apenas `MINE`, `NOT_MINE` ou `UNSURE` |
| `POST /api/removals` | Exige `confirm=true`, decisão `MINE` e URL oficial cadastrada |
| `PATCH /api/removals/{id}` | Permite atualizar status, mas `COMPLETED` exige evidência ou confirmação registrada |
| `GET /api/audit-log` | Expõe trilha local sem segredos ou valores brutos desnecessários |

A API deve validar domínio de URLs oficiais contra a fonte cadastrada. Não deve aceitar uma URL arbitrária recebida de um resultado público como endereço de exclusão. A URL de ação deve ser previamente verificada e mantida no catálogo da fonte.

## 6. Controles mínimos de segurança

O ZEUS deve aplicar allowlist de fontes, escopo por case, minimização de dados, mascaramento, retenção, rate limiting, deduplicação, hash de evidência, logs sem segredos e parada diante de qualquer controle humano. Também deve separar visualmente “resultado encontrado”, “candidato confirmado pela cliente” e “remoção concluída”. Essas três afirmações não são equivalentes.

O sistema não deve consultar bases vazadas, comprar dados pessoais para enriquecer um perfil, usar credenciais reutilizadas, enumerar contas por tentativa e erro, fazer credential stuffing, contornar mecanismos anti-bot ou inferir atributos sensíveis. Qualquer integração que não documente origem, finalidade, retenção e direito de exclusão deve permanecer desabilitada ou em `REQUIRES_REVIEW`.

## Referências

[1]: https://developers.google.com/custom-search/v1/overview "Google Custom Search JSON API — Overview"
[2]: https://learn.microsoft.com/en-us/python/api/overview/azure/cognitiveservices/bing-web-search-api-readme?view=azure-python "Microsoft Learn — Bing Web Search API"
[3]: https://docs.github.com/en/rest "GitHub REST API documentation"
[4]: https://github.com/smicallef/spiderfoot "SpiderFoot — open source OSINT automation"
[5]: https://www.maltego.com/ "Maltego — OSINT and investigation platform"
[6]: https://hunch.ly/ "Hunchly — capture, organize, and preserve online research"
[7]: https://policies.tinder.com/privacy "Tinder Privacy Policy"
[8]: https://policies.tinder.com/terms "Tinder Terms of Use"
[9]: https://bumble.com/privacy-policy/en-us "Bumble Privacy Policy"
[10]: https://bumble.com/en-us/terms "Bumble Terms and Conditions"
[11]: https://help.hinge.co/hc/en-us/articles/360004792234-How-can-I-make-a-Privacy-Request "Hinge — Privacy Request"

## 7. Boas práticas para adaptadores oficiais

A primeira regra é **provar a autorização antes de escrever código**. Para cada fornecedor, o ZEUS deve manter uma ficha de conformidade com o endpoint utilizado, documentação vigente, escopos OAuth, tipos de dados, finalidade, retenção, quota, política de revogação, contato do fornecedor e data da última revisão. Se a documentação não disser que o uso pretendido é permitido, a fonte deve permanecer `REQUIRES_REVIEW` ou `MANUAL`.

A segunda regra é usar o **menor privilégio possível**. Uma busca de conteúdo público deve usar uma chave ou escopo de leitura pública; não deve pedir permissão de escrita, acesso a mensagens, seguidores privados ou conta completa. A documentação do YouTube, por exemplo, exige transparência, consentimento ativo, escopos contextuais, não coleta de credenciais e revogação clara; também determina que ações iniciadas sobre recursos do YouTube sejam claramente identificadas e iniciadas pelo usuário [12].

A terceira regra é separar credenciais por fornecedor e cliente de API. O adaptador deve carregar segredos somente do ambiente local seguro, nunca do SQLite, código-fonte, logs ou pacote distribuível. Tokens devem ter rotação, expiração, revogação e escopo limitado. No GitHub, a documentação oficial recomenda autenticação adequada, paginação, respeito a rate limits, armazenamento seguro das credenciais e uso da versão de API declarada [3].

A quarta regra é tratar quota e limites como parte do contrato. O adaptador deve ler cabeçalhos de quota quando disponíveis, implementar backoff, respeitar `Retry-After`, limitar concorrência e registrar apenas métricas agregadas. Não deve alternar tokens para contornar limites, criar identidades falsas, distribuir requests por proxies ou repetir uma consulta bloqueada. No Reddit, os termos da Data API e a documentação do serviço definem limites, condições de uso e requisitos para clientes OAuth [13] [14].

A quinta regra é preservar a representação original do fornecedor. O ZEUS pode normalizar URLs, deduplicar e anexar metadados próprios, mas deve separar esses campos dos dados retornados. Não deve misturar resultados de fontes diferentes e apresentá-los como se fossem resultados do fornecedor. Quando uma API exige que a interface preserve a identidade ou a funcionalidade do serviço, o adaptador deve cumprir essa exigência ou não utilizar a integração.

A sexta regra é implementar **fail closed**. Diante de erro de escopo, token inválido, mudança de contrato, resposta inesperada, CAPTCHA, login, bloqueio anti-bot, conteúdo privado ou exigência de consentimento, o job deve parar e mudar para `REQUIRES_CONFIGURATION`, `MANUAL_REQUIRED` ou `BLOCKED`. Não deve trocar automaticamente para scraping, endpoint reverso ou navegador automatizado.

A sétima regra é fornecer revogação e apagamento local. O usuário deve conseguir desconectar o fornecedor, invalidar o token e remover os dados armazenados pelo adaptador. A aplicação deve manter uma rotina de reconciliação para identificar tokens revogados e apagar os dados associados no prazo definido pelo fornecedor e pela política de retenção do ZEUS.

### Checklist de aprovação de um adaptador

| Controle | Evidência exigida antes de ativar |
|---|---|
| Legalidade contratual | URL e versão dos termos, política de API e finalidade compatível |
| Autenticação | OAuth ou chave oficial, escopo mínimo e segredo fora do banco |
| Dados | Campos retornados, minimização, retenção e mascaramento definidos |
| Operação | Quota, paginação, backoff, `Retry-After`, timeout e cancelamento |
| Segurança | Sem scraping alternativo, sem proxy evasivo, sem credenciais de usuário |
| Usuário | Consentimento, revogação, explicação da ação e autoridade final |
| Evidência | URL, timestamp, hash e origem preservados separadamente dos dados inferidos |
| Manutenção | Versão da API, monitoramento de depreciação e responsável pela revisão |

## Referências adicionais

[12]: https://developers.google.com/youtube/terms/developer-policies "YouTube API Services — Developer Policies"
[13]: https://redditinc.com/policies/data-api-terms "Reddit — Data API Terms"
[14]: https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki "Reddit Help — Data API Wiki"
