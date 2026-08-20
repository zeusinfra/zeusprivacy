# ZEUS Privacy — conexão móvel local e licença Premium Polygon

## Conexão Android sem abrir a API na rede

O backend continua limitado a `127.0.0.1:8000` no Windows. Para conectar um telefone físico, inicie o ZEUS e, com o aparelho conectado por USB e a depuração autorizada, execute:

```powershell
.\scripts\mobile-connect.ps1
```

O script confirma o funcionamento local e configura `adb reverse tcp:8000 tcp:8000`. O aplicativo Android usará `http://127.0.0.1:8000/api`; o ADB encaminhará essa conexão para o computador sem publicar o FastAPI na LAN ou na Internet.

## Política Premium inicial

| Plano | Clientes | Auditorias | PDF oficial | Busca de imagens |
|---|---:|---:|---:|---:|
| Básico | 1 | 3 por 30 dias | Não | Não |
| Premium | Ilimitados | Ilimitadas | Sim | Sim |

O plano Premium inicial custa **19,99 USDT0**, acrescido de até seis casas decimais para tornar cada pedido identificável. A licença dura 30 dias a partir da confirmação on-chain. Os parâmetros podem ser alterados pelo operador por variáveis de ambiente locais.

## Confirmação automática on-chain

O backend cria um pedido de pagamento com endereço, token, valor único, bloco de referência e prazo de 24 horas. Enquanto o ZEUS estiver em execução, ele consulta a Polygon periodicamente. Um pagamento só é confirmado quando a transferência ERC-20 contém simultaneamente: **rede Polygon PoS (chain ID 137)**, contrato USDT0 permitido, carteira destinatária configurada, valor exato, recibo de sucesso e pelo menos 12 confirmações. A verificação usa JSON-RPC em modo somente leitura; o sistema não guarda seed phrase, chave privada ou autorização de carteira. O USDT0 usa 6 casas decimais conforme sua documentação técnica. [1] [2]

| Variável | Padrão local | Finalidade |
|---|---|---|
| `ZEUS_PREMIUM_ENFORCEMENT` | `true` | Ativa os limites de licença. |
| `ZEUS_PREMIUM_PRICE_USDT` | `19.99` | Valor-base do período Premium. |
| `ZEUS_PREMIUM_DAYS` | `30` | Duração da licença após confirmação. |
| `ZEUS_POLYGON_MIN_CONFIRMATIONS` | `12` | Número mínimo de blocos posteriores à transação. |
| `ZEUS_PREMIUM_POLYGON_RECEIVER` | `0xc5e767F25846794eb9E00772f0ef4B50b1CCbE47` | Carteira pública que recebe o pagamento. |
| `ZEUS_POLYGON_USDT0_TOKEN` | `0xc2132D05D31c914A87C6611C10748AEb04B58e8F` | Contrato USDT0 aceito na Polygon. |
| `ZEUS_POLYGON_RPC_URL` | `https://polygon-rpc.com` | Endpoint JSON-RPC de leitura; um provedor próprio pode ser configurado. |

> O aplicativo deve mostrar o endereço e o contrato completos. Não aceite tokens apenas pelo nome “USDT”, não use comprovantes como evidência de pagamento e nunca peça seed phrase ou chave privada.

## Referências

[1] [USDT0 Developer Guide — contratos ERC-20 e 6 casas decimais](https://docs.usdt0.to/technical-documentation/developer/)

[2] [Ethereum JSON-RPC API — consultas de blocos, logs e recibos](https://ethereum.org/developers/docs/apis/json-rpc/)
