# Arquitetura forense local — ZEUS + SpiderFoot

## Objetivo

O SpiderFoot é executado como serviço local isolado e exposto somente em `127.0.0.1:5001`. O backend ZEUS permanece o ponto único de orquestração, aplica a política de fontes permitidas e converte observações em candidatos que exigem revisão humana.

## Fluxo de evidência

1. O operador confirma um cliente, identificadores e fontes permitidas no ZEUS.
2. O backend cria uma execução com timeout, limite de concorrência e política forense registrada.
3. O SpiderFoot recebe somente os identificadores autorizados e retorna metadados de fonte.
4. O ZEUS registra hash, URL, módulo, horário, confiança e explicação de correlação.
5. A interface desktop e o aplicativo exibem as observações como `REQUIRES_REVIEW`; nenhuma remoção, atribuição de identidade ou ação externa é automática.

## Preparação para OpenCTI

O modelo local conserva campos compatíveis com STIX 2.1 para futura exportação a OpenCTI. O OpenCTI não é iniciado neste computador porque a pilha oficial precisa de recursos superiores aos disponíveis no Docker local atual. Nenhum token OpenCTI é criado ou armazenado até existir infraestrutura adequada.

## Limites ativos

O adaptador não usa credenciais de terceiros, login automatizado, CAPTCHA/2FA bypass, Tor, proxy rotativo, dark web, varredura ativa ou exploração. Somente fontes públicas ou APIs oficiais explicitamente liberadas podem participar da execução.
