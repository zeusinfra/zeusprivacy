# Pesquisa para a arquitetura OSINT do ZEUS

## Fontes oficiais consultadas

A documentação da [Google Custom Search JSON API](https://developers.google.com/custom-search/v1/overview) descreve uma API REST que retorna resultados públicos de web ou imagens em JSON por meio de um Programmable Search Engine. A própria página informa que o serviço está fechado para novos clientes e tem descontinuação prevista para 1º de janeiro de 2027; clientes existentes possuem limites e cobrança definidos pela documentação. A consequência arquitetural é tratar a integração como fonte opcional e versionada, nunca como uma capacidade universal.

A documentação do [Bing Web Search API](https://learn.microsoft.com/en-us/python/api/overview/azure/cognitiveservices/bing-web-search-api-readme?view=azure-python) descreve uma API oficial para busca web e informa que as APIs estão em processo de migração para Bing Search Services. A integração deve ficar atrás de configuração explícita, controle de quota e monitoramento de mudanças do fornecedor. O ZEUS não deve fazer scraping de páginas de resultados do Bing ou Google para substituir uma API oficial.

A documentação do [GitHub REST API](https://docs.github.com/en/rest) confirma que o GitHub possui uma API documentada. Ela pode ser usada para recursos públicos permitidos, respeitando autenticação, limites, escopo e visibilidade; não deve ser usada para acessar conteúdo privado sem autorização.

## Limite das plataformas de relacionamento

As plataformas de relacionamento normalmente controlam a descoberta dentro de aplicativos autenticados e oferecem exclusão ou privacidade por configurações, suporte ou formulários próprios. Uma API de busca web pode encontrar menções públicas indexadas, mas não transforma um perfil interno do Tinder, Bumble, Hinge ou outro serviço em um registro público pesquisável. A arquitetura deve tratar cada resultado como candidato e exigir confirmação humana.

Referências oficiais de exemplo: [Tinder Privacy](https://policies.tinder.com/privacy), [Tinder Terms](https://policies.tinder.com/terms), [Bumble Privacy](https://bumble.com/privacy-policy/en-us), [Bumble Terms](https://bumble.com/en-us/terms), [Hinge Privacy](https://hinge.co/privacy) e [Hinge Privacy Request](https://help.hinge.co/hc/en-us/articles/360004792234-How-can-I-make-a-Privacy-Request).

## Ferramentas OSINT e o papel de cada uma

O [SpiderFoot](https://github.com/smicallef/spiderfoot) automatiza módulos de coleta e correlação sobre entidades como e-mail, telefone, username e nome, com interface web/CLI, exportação e banco SQLite. A amplitude é útil para triagem, mas exige uma política de fontes: cada módulo deve ser aprovado, possuir justificativa e ser desativado quando fizer scraping ou consultar bases incompatíveis com a finalidade do ZEUS.

O [Maltego](https://www.maltego.com/) funciona como plataforma de investigação e grafo, agregando transformações e provedores de dados para relacionar entidades. Ele é mais adequado para análise exploratória e correlação visual do que para exclusão de contas. A existência de muitos provedores não transforma dados de terceiros em prova de identidade.

O [Hunchly](https://hunch.ly/) é focado em captura e preservação: registra URL, timestamps, hashes, capturas de página, organização e trilha de auditoria. Esse modelo é diretamente aplicável à camada de evidências do ZEUS, desde que a captura seja limitada a páginas públicas e os dados sensíveis sejam minimizados.
