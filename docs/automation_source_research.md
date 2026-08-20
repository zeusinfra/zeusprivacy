# Pesquisa de capacidades oficiais das fontes

## GitHub REST API — Search users
URL: https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10#search-users

A documentação oficial informa que o endpoint Search users encontra usuários por vários critérios, retorna até 100 resultados por página e restringe os resultados a usuários com mais de 42 repositórios ou mais de 1.000 seguidores quando usada a consulta de exemplo. O endpoint não aceita autenticação e inclui somente usuários publicamente visíveis; para recursos públicos, a documentação também informa que a API pode funcionar sem autenticação. O endpoint pode retornar metadados públicos de login, nome e, quando solicitado, e-mail público. Deve respeitar limites de rate limit e não deve ser usado para acessar recursos privados.

## YouTube Data API — Search list
URL: https://developers.google.com/youtube/v3/docs/search/list

A documentação oficial informa que search.list retorna vídeos, canais e playlists que correspondem aos parâmetros de consulta. A operação exige o parâmetro part, aceita q e type, e tem impacto de quota de 100 unidades por chamada no bucket Search Queries. A implementação oficial exige uso de uma API configurada no Google Developers Console; erros de quota e autorização devem ser tratados. Não deve ser substituída por scraping automático quando a API oficial é o caminho documentado.

## Conclusão preliminar

GitHub é candidato a um conector automático limitado para pesquisa de usuários públicos, preferencialmente via API oficial e com rate limit explícito. YouTube é candidato a um conector automático somente depois de configurar uma chave oficial e controlar quota. Nenhum dos dois deve ser classificado como automação irrestrita. Fontes que exigem login, 2FA, CAPTCHA, verificação de identidade ou consentimento continuam com intervenção humana.

## X API — lookup por username
URL consultada: https://docs.x.com/x-api/users/lookup-by-username

A página oficial da documentação foi consultada, mas a renderização dinâmica não expôs o conteúdo textual no navegador desta sessão. Por isso, a API X não será marcada como automática sem confirmação adicional da documentação, autenticação e plano/quota disponíveis. A fonte permanece restrita até que um Bearer Token oficial e os limites aplicáveis sejam configurados e verificados.

## Reddit Data API
URL: https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki

A documentação oficial do Reddit informa que clientes devem autenticar com token OAuth registrado, usar User-Agent único e descritivo, respeitar os Developer/Data API Terms e os limites publicados. O Reddit informa que tráfego sem OAuth/login pode ser bloqueado e que o limite gratuito documentado é de 100 consultas por minuto por client id OAuth. Portanto, Reddit pode ser automatizado apenas após configurar credenciais OAuth oficiais e o User-Agent; não deve ser tratado como pesquisa pública anônima.
