# Instalação Windows 11

Na raiz do projeto, abra PowerShell e execute `Set-ExecutionPolicy -Scope Process Bypass` seguido de `./scripts/install.ps1`. O instalador cria o ambiente virtual, instala dependências compatíveis com Python 3.12+, instala dependências frontend e Chromium, cria diretórios, executa `alembic upgrade head`, faz o seed controlado das 45 fontes e executa o health-check.

Depois execute `./scripts/start.ps1`. O backend inicia em `http://127.0.0.1:8000`, o frontend em `http://127.0.0.1:5173` e o navegador padrão é aberto. `./scripts/stop.ps1` encerra os serviços. `./scripts/health-check.ps1` verifica os componentes locais e a configuração dos connectors.

Para executar uma auditoria real, cadastre o cliente, confirme os identificadores autorizados e abra **Auditorias > Nova auditoria**. O modal carrega automaticamente todos os identificadores existentes e pré-seleciona somente fontes executáveis. Google Search e Bing usam pesquisa pública sob revisão humana; GitHub usa a REST API oficial para perfis públicos; Have I Been Pwned exige `HIBP_API_KEY`; YouTube exige `YOUTUBE_API_KEY`; X exige `X_BEARER_TOKEN`; e Reddit exige OAuth com `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` e `REDDIT_USER_AGENT`. YouTube, X e Reddit ficam disponíveis como automação condicionada, mas não são pré-selecionados enquanto suas credenciais oficiais não estiverem configuradas. As demais fontes permanecem manuais por exigirem login, 2FA, CAPTCHA, verificação de identidade, consentimento ou conector oficial ainda não validado. Um ciclo concluído com avisos é persistido, mas não inventa exposições: resultados só são registrados quando retornados pela fonte consultada.

Para backup use `./scripts/backup.ps1`. Para restaurar, encerre os serviços e execute `./scripts/restore.ps1 -BackupFile <caminho-do-zip>`. O restore preserva o banco anterior com sufixo `before_restore`. Nunca coloque chaves em `.env.example`; use uma variável de ambiente protegida ou o gerenciador de credenciais do Windows.

## Busca reversa visual

A interface **Busca por imagem** aceita uma foto JPEG, PNG ou WebP autorizada pela titular. O ZEUS remove metadados EXIF, calcula um hash SHA-256 e mantém o arquivo localmente por 30 dias por padrão, conforme `ZEUS_IMAGE_RETENTION_DAYS`.

A integração automática disponível é o **Google Cloud Vision Web Detection**, que exige um projeto Google Cloud, billing, a API Vision habilitada e `GOOGLE_VISION_API_KEY` ou `GOOGLE_VISION_ACCESS_TOKEN`. Esse recurso localiza referências públicas e imagens correspondentes; não é Google Lens, não é reconhecimento facial e não confirma que uma página pertence à cliente.

Google Lens, PimEyes e ClientsOSINT são exibidos como fontes **manuais/requerem revisão**. Não configure scraping, automação de navegador, login de terceiros, proxies evasivos, CAPTCHA, 2FA ou endpoints privados. Use esses serviços apenas manualmente, com autorização da titular e segundo os termos e políticas vigentes de cada fornecedor.

Todos os resultados visuais entram como `IMAGE_SEARCH` e `REQUIRES_REVIEW`. A cliente deve classificar cada candidato como `MINE`, `NOT_MINE` ou `UNSURE`. Uma correspondência visual não autoriza remoção automática; a exclusão deve seguir a página oficial do site original, com ação humana.

## Corpus local de similaridade visual

A versão atual inclui um módulo local de hashes perceptuais baseado em Pillow, sem exigir ImageHash, Docker, WSL ou serviço externo. A tela **Busca por imagem** permite armazenar uma imagem de consulta ou uma referência autorizada, removendo EXIF e calculando SHA-256, pHash, dHash, wHash e colorhash. Use **Comparar com corpus local** para ordenar os ativos autorizados da mesma cliente por similaridade técnica.

O corpus local não é um índice da web e não confirma a identidade de uma pessoa. Para pesquisar referências públicas externas, use apenas os adaptadores oficiais disponíveis no catálogo, como Google Cloud Vision Web Detection, ou procedimentos manuais expressamente identificados. Cada correspondência visual continua sujeita à revisão humana.
