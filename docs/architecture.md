# Arquitetura ZEUS Privacy Intelligence V3

O ZEUS é organizado como uma aplicação local-first com FastAPI e SQLite no backend e React/Vite no frontend. O backend mantém a fronteira de segurança entre dados locais, conectores de internet e ações oficiais de remoção.

```text
React/Vite :5173
      |
FastAPI :8000
      |
SQLite + data/evidence + data/reports + data/backups
      |
Connector SDK -> HIBP / HTTP source templates / fontes manuais
```

## Camadas

| Camada | Responsabilidade |
|---|---|
| Core/API | Validação, CORS localhost, persistência, health e logs |
| Identity | Identificadores normalizados, confiança e origem |
| Case | Escopo, prioridade, status e timeline |
| Source Catalog | Capacidades verificadas, documentação e política de automação |
| Discovery | Consultas autorizadas, limites, scanner HTTP configurável e HIBP |
| Exposure | Findings, status, risco e vínculo com scan/case/identidade |
| Evidence | Arquivos mínimos locais, excerpt e SHA-256 |
| Graph | Nós e relações determinísticas explicáveis |
| Risk/Score | Cálculo reproduzível, pesos e superfície de ataque |
| Removal | Solicitação preparada, confirmação humana e acompanhamento |
| Monitoring | Ciclos one-time, histórico e comparação inicial |
| Reports | PDF, CSV e JSON baseados exclusivamente nos dados locais |

A confiança de uma descoberta é separada da identidade do titular. Um nome coincidente não é suficiente para confirmar uma correlação. Cada fonte sem confirmação oficial permanece em revisão, e capacidades não implementadas são declaradas como indisponíveis.
