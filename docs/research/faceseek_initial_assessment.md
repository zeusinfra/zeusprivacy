# Avaliação inicial — FaceSeek API

**Data da avaliação:** 20 de agosto de 2026.

## Evidências consultadas

| Origem | Constatação relevante |
|---|---|
| Repositório `faceseek-online/face-search-api` | O repositório público contém somente um README e um único commit; não há arquivo de licença, código de servidor nem release publicado visível. |
| README do repositório | A integração descrita exige `API_HOST` e `API_KEY`, usa endpoint de busca facial e recomenda clientes Gradio. |
| Página oficial de desenvolvedores | O serviço apresenta API REST com autenticação por `X-API-Key`, cobrança pré-paga e custo declarado por busca facial. |

## Decisão de integração

O FaceSeek não será adotado como substituto silencioso dos hashes locais do ZEUS nem como mecanismo de atribuição de identidade. Caso seja integrado, será um **conector externo opcional**, desabilitado por padrão e sujeito a todos os controles abaixo:

1. A imagem deve pertencer à cliente ou constar no escopo autorizado documentado.
2. A interface deve exibir aviso de que a imagem será enviada a um serviço de terceiros e exigir confirmação explícita a cada busca.
3. A chave deve permanecer somente em variável de ambiente local, nunca em SQLite, logs, relatório, navegador ou repositório.
4. A resposta deve ser convertida em candidato `REQUIRES_REVIEW`; nenhuma correspondência deve confirmar identidade, abrir remoção ou acionar monitoramento automaticamente.
5. O adaptador deve falhar de modo seguro se não houver chave, se o host não usar HTTPS ou se os campos de resposta não forem reconhecidos.

## Condição pendente

Antes da ativação operacional, é necessário confirmar os termos de uso e a política de privacidade aplicáveis ao endpoint contratado, inclusive retenção, suboperadores, local de tratamento e fluxo de exclusão de imagens biométricas. A avaliação inicial não encontrou uma licença de software no repositório público.

## Referências

1. https://github.com/faceseek-online/face-search-api
2. https://www.faceseek.online/developers
