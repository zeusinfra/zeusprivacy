# Pesquisa de plataformas de relacionamento

## Tinder
URL: https://policies.tinder.com/terms/intl/en/?lang=en
Data consultada: 19/08/2026.

Os termos oficiais do Tinder vinculam o uso do website e aplicativo aos termos, política de privacidade e diretrizes da comunidade. A plataforma exige que o usuário cumpra leis aplicáveis e reserva poderes sobre acesso e contas. Não foi identificada uma API pública documentada para descoberta de perfis de terceiros. A automação de login, navegação interna, coleta de perfis ou mensagens não deve ser implementada.

## Bumble
URL: https://bumble.com/en-us/terms

A página oficial informa expressamente que raspar ou replicar qualquer parte do aplicativo sem consentimento prévio é proibido, incluindo meios automatizados fora das interfaces publicadas, salvo autorização específica por acordo separado. Portanto, o ZEUS não deve automatizar scraping, login, swiping, leitura de mensagens ou coleta de perfis internos do Bumble.

## Conclusão inicial

Para Tinder e Bumble, o caminho seguro é manter um fluxo manual documentado, com links oficiais, autorização da cliente e registro apenas de informações que ela própria forneça ou de URLs públicas obtidas legitimamente. Não é apropriado transformar endpoints internos, APIs reversas ou bots encontrados na internet em conectores de produção.

## Badoo
URL: https://badoo.com/terms

A página oficial de termos carregou em uma tela dinâmica e não expôs texto legível nesta sessão. Sem confirmação textual suficiente da API ou das restrições, o Badoo permanecerá manual. Não será usado scraping, API reversa ou automação de login.

## Hinge
URL: https://help.hinge.co/hc/en-us/articles/49657802257683-Note-on-Third-Party-Automated-Tools
Atualizado em 30/06/2026.

O Help Center oficial do Hinge informa que autoswipers, bots, scrapers e qualquer software de automação de terceiros violam os Termos de Uso. A conta pode ser banida e a criação/distribuição dessas ferramentas também é proibida. Hinge deve permanecer manual, sem automação de login, navegação, swiping, coleta de perfis ou mensagens.

## OkCupid
URL: https://okcupid-app.zendesk.com/hc/en-us/articles/23941864418203-Terms-Conditions

Os termos oficiais do OkCupid proíbem o uso de robôs, crawlers, ferramentas de pesquisa/recuperação, proxies ou qualquer dispositivo manual ou automático para acessar, recuperar, indexar, fazer data mining, reproduzir ou contornar a estrutura de navegação e apresentação do serviço. OkCupid deve permanecer manual para esse caso.

## Plenty of Fish
URL: https://policies.pof.com/terms/

Os termos oficiais do POF foram consultados. A página descreve moderação automatizada da própria plataforma, mas isso não constitui uma API pública de consulta de perfis para terceiros. Não foi encontrada uma interface oficial de descoberta de perfis autorizada para o ZEUS. O POF permanece manual; não será usado scraping, login automatizado ou API reversa.

## Grindr
URL: https://www.grindr.com/terms-of-services/en-us

Os termos oficiais do Grindr informam que a plataforma é destinada exclusivamente a adultos e que não verifica identidade, intenções, saúde ou veracidade das informações dos usuários. A documentação também indica que o serviço não deve ser acessado por robot, spider, scraper ou outros meios automatizados sem permissão expressa, e proíbe contornar mecanismos de proteção. Grindr deve permanecer manual, sem coleta automatizada de perfis, localização, conteúdo ou mensagens.

## Feeld
URL: https://feeld.co/about/terms

Os termos oficiais do Feeld proíbem expressamente robots, spiders e dispositivos automáticos para acessar, monitorar ou copiar material da plataforma, além de proibirem processos manuais de monitoramento/cópia sem autorização expressa. Feeld permanece manual.

## Matriz operacional do ZEUS

A classificação abaixo descreve o estado do catálogo local, não uma autorização para acessar contas de terceiros. A automação só será executada quando houver um conector oficial aprovado, credenciais válidas e um identificador compatível.

| Plataforma | Estado no ZEUS | Dados permitidos no fluxo atual | Motivo da classificação |
|---|---|---|---|
| Tinder | Manual | URL ou informação pública fornecida legitimamente | Sem API pública de descoberta validada; termos e segurança impedem scraping e login automatizado. |
| Bumble | Manual | URL ou informação pública fornecida legitimamente | Termos proíbem replicação e acesso automatizado fora das interfaces publicadas. [2] |
| Badoo | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| Happn | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| Hinge | Manual | URL ou informação pública fornecida legitimamente | Hinge proíbe bots, scrapers, autoswipers e qualquer automação de terceiros. [3] |
| OkCupid | Manual | URL ou informação pública fornecida legitimamente | Termos proíbem robôs, crawlers, data mining e reprodução automatizada. [4] |
| Match | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| Plenty of Fish | Manual | URL ou informação pública fornecida legitimamente | Moderação automatizada própria não equivale a API pública de consulta para terceiros. [5] |
| Facebook Dating | Manual | URL ou informação pública fornecida legitimamente | Recurso autenticado; não há conector público de descoberta de terceiros validado. |
| Grindr | Manual | URL ou informação pública fornecida legitimamente | Termos proíbem robots, spiders, scrapers e automação sem permissão expressa; dados podem ser sensíveis. [6] |
| Feeld | Manual | URL ou informação pública fornecida legitimamente | Termos proíbem robôs, monitoramento e cópia automatizada sem autorização escrita. [7] |
| HER | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| Taimi | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| Coffee Meets Bagel | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| eHarmony | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| Meetic | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| Muzz | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |
| The League | Manual | URL ou informação pública fornecida legitimamente | API pública de descoberta não validada nesta instalação. |

A ausência de automação não impede o registro legítimo de um URL público fornecido pela própria cliente ou obtido por meio de um canal autorizado. Nesse caso, o ZEUS pode documentar a fonte, o momento da coleta, a finalidade, a autorização e a necessidade de revisão humana, sem tentar abrir conta, entrar em sessão, enviar mensagens, fazer matching, realizar swiping ou coletar localização.

## Referências

[1]: https://policies.tinder.com/terms/intl/en/?lang=en "Tinder Terms of Use"
[2]: https://bumble.com/en-us/terms "Bumble Terms and Conditions"
[3]: https://help.hinge.co/hc/en-us/articles/49657802257683-Note-on-Third-Party-Automated-Tools "Hinge — Note on Third Party Automated Tools"
[4]: https://okcupid-app.zendesk.com/hc/en-us/articles/23941864418203-Terms-Conditions "OkCupid Terms & Conditions"
[5]: https://policies.pof.com/terms/ "Plenty of Fish Terms of Use Agreement"
[6]: https://www.grindr.com/terms-of-services/en-us "Grindr Terms and Conditions of Service"
[7]: https://feeld.co/about/terms "Feeld Terms of Use — US"
