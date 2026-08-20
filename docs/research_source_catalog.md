# Pesquisa oficial do Source Catalog

## Have I Been Pwned

Fonte: https://haveibeenpwned.com/API/V3

A documentação oficial informa que a API v3 é a versão atual. Consultas de contas por e-mail exigem uma chave `hibp-api-key` em APIs autenticadas. A API de Pwned Passwords é gratuita e usa k-anonymity, sem exigir chave. Cada requisição deve usar User-Agent identificável. O sistema não deve armazenar senhas, hashes desnecessários ou dumps; deve persistir apenas metadados mínimos de exposição.

## DeHashed

Fonte: https://dehashed.com/api

A página oficial descreve o Search API do DeHashed como integração para aplicativos, com documentação vinculada em https://app.dehashed.com/documentation/api. O uso exige credenciais e deve ser opcional, dependente de configuração explícita do operador. O catálogo deve marcar a API como disponível, mas a automação como restrita até que termos, credenciais e limites sejam configurados.

## Decisão

O primeiro conector real pode ser o Have I Been Pwned, com chave opcional em variável de ambiente e sem armazenamento de segredos no banco. DeHashed será catalogado como API oficial restrita, sem ativação automática. Serviços sem API oficial confirmada permanecerão com `api_available=false` ou `unknown`, conforme a evidência disponível.
