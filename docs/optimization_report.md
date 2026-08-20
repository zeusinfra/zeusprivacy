# ZEUS Privacy Intelligence V3 — Relatório de otimização

**Estado:** código validado no sandbox Linux e pacote distribuível atualizado em 20 de agosto de 2026. O produto continua local-first: FastAPI em `127.0.0.1:8000`, React/Vite em `127.0.0.1:5173` e SQLite no diretório local do projeto.

## Melhorias entregues

| Área | Implementação | Resultado operacional |
|---|---|---|
| Compatibilidade do frontend | Substituição de `replaceAll` por `split().join()` e correção da expressão regular de capitalização | Build TypeScript compatível com o alvo atual, sem elevar silenciosamente o target do projeto |
| Experiência mobile | Menu lateral recolhível, backdrop de fechamento, breakpoints em 1250, 900 e 480 px, tabelas roláveis e formulários empilhados | Navegação utilizável em telas pequenas sem remover capacidades do desktop |
| Catálogo de fontes | Cards por categoria, busca textual, filtros de categoria, uso, estado e automação, além de matriz comparativa de capacidades | Consulta rápida de API oficial, pesquisa, remoção, ação manual e estado de verificação |
| API de fontes | Query parameter `source_type` no endpoint `GET /api/sources` e cliente HTTP com parâmetros estruturados | Facetas operacionais disponíveis para integrações futuras sem alterar a regra de allowlist |
| Correlação OSINT | Novo motor local `backend/app/engines/correlation.py` e endpoint `GET /api/clients/{id}/correlation` | Agrupamento por identificador normalizado e sinalização de domínio compartilhado, sem concluir identidade automaticamente |
| Confiança explicável | Campo `confidence_explanation` em findings e chips de fatores na revisão | O operador vê por que um resultado foi priorizado e quais fatores ainda dependem de revisão |
| Revisão humana | Resumo de correlação e pistas de domínio na tela de candidatos; decisões `MINE`, `NOT_MINE` e `UNSURE` preservadas | Nenhum resultado é removido automaticamente; `MINE` continua sendo apenas a confirmação necessária para abrir o canal oficial |
| Documentação | `docs/api.md` atualizado com o contrato da correlação e os limites do score | Procedimento auditável para manutenção e operação local |

## Garantias preservadas

> A correlação local é uma ferramenta de priorização de revisão. Ela não é reconhecimento facial, não prova titularidade, não contorna autenticação, não pesquisa áreas privadas e não dispara solicitação de remoção.

O sistema mantém a política de não executar login, CAPTCHA, 2FA, verificação de identidade, scraping proibido ou engenharia reversa de endpoints. Fontes sem documentação oficial permanecem manuais ou sujeitas a revisão. Breach metadata continua minimizado e não contém senhas ou dumps.

## Validação técnica

| Verificação | Resultado |
|---|---:|
| Testes isolados do backend antes da correlação | 12 passaram |
| Testes isolados do backend após a correlação | **14 passaram** |
| Build `tsc -b && vite build` | **Passou** |
| Erro `replaceAll` | **Corrigido** |
| Pacote sem banco, imagens, `dist`, `node_modules` ou `.env` | **Confirmado por inspeção do ZIP** |

O build emite apenas o aviso padrão de chunk JavaScript acima de 500 kB; não há erro de compilação. Os testes exibem avisos de depreciação de dependências, sem falhas funcionais.

## Implantação no Windows

A sincronização automática para `C:\Users\geniu\OneDrive\Documentos\zeusData\zeus-privacy` ficou pendente porque o computador Windows conectado ao ambiente não estava disponível: o sidecar remoto retornou `not connected` e o volume `/mnt/.../zeusData` não estava montado durante a tentativa. Portanto, não é correto declarar que o processo Windows foi reiniciado nesta sessão.

Quando o computador estiver conectado, executar no PowerShell dentro de `zeus-privacy`:

```powershell
.\scripts\stop.ps1
.\scripts\start.ps1
```

O pacote `zeus-privacy-v3.zip` contém o código otimizado e pode ser extraído sobre uma cópia do projeto preservando `data\database`, `data\images` e `data\logs`. Faça backup local desses três diretórios antes de substituir o código. Não copie arquivos `.env` para o pacote.
