# Plugins

Plugins vivem em `plugins/<nome>/manifest.json`. O registro do ZEUS apenas lê e valida os manifestos; ele não executa código de terceiros automaticamente. Capabilities permitidas são `DISCOVERY`, `BREACH`, `REMOVAL`, `MONITORING` e `ACCOUNT`. Permissões padrão são somente leitura de cliente, execução de scan, visualização de evidência e preparação de remoção.

Um manifesto com capability ou permissão fora da política aparece como `REQUIRES_REVIEW` em `GET /api/plugins`. A execução de um connector externo deve exigir revisão de código, escopo, credenciais e autorização do operador. Não é permitido conceder acesso irrestrito ao filesystem, banco ou segredos por meio de um plugin.
