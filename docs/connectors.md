# Connectors e Source Catalog

Cada connector declara capabilities antes de ser utilizado. A interface `PrivacyConnector` permite descoberta, verificação, evidência, solicitação de remoção e consulta de status, mas cada operação pode permanecer indisponível quando a fonte não oferece API ou procedimento oficial.

O connector HIBP é o primeiro implementado. A consulta autenticada usa a API oficial e retorna somente metadados necessários. Pwned Passwords usa k-anonymity em memória; o sistema não recebe nem persiste a senha, dump ou hash completo.

O connector HTTP configurável aceita somente templates fornecidos pelo operador e registra timeout, falha e resultados retornados. Ele não descobre endpoints automaticamente e não contorna bloqueios. Fontes sem template são manual-only. A saúde de uma fonte deve ser atualizada por verificação explícita e pode ficar `REQUIRES_REVIEW`.
