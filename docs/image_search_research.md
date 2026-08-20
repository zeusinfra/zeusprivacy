
## Verificação de disponibilidade e privacidade

A [Google Cloud Vision Web Detection](https://cloud.google.com/vision/docs/detecting-web) oferece uma API oficial para detectar referências públicas de uma imagem. A resposta pode conter entidades, imagens com correspondência total ou parcial, páginas com imagens correspondentes, imagens visualmente semelhantes e rótulos prováveis. Ela exige projeto Google Cloud, autenticação, ativação da API e billing; não é o mesmo produto que uma API pública do Google Lens.

A documentação oficial encontrada para [PimEyes](https://pimeyes.com/en/privacy-policy) descreve um serviço web de busca facial, políticas de upload, retenção e opt-out/takedown, mas não foi localizada uma API pública de desenvolvedor que possa ser ativada no ZEUS. A política informa que fotos, dados de conta, resultados e dados de solicitação podem ser processados; também descreve retenções específicas e transferência internacional. Portanto, PimEyes deve ser tratado como **fluxo manual assistido**, a menos que o fornecedor forneça contrato e API oficial diretamente ao operador.

A página pública do [ClientsOSINT](https://clientsosint.com/blog/reverse-image-search-guide) descreve busca facial e afirma usar uma API externa, com exclusão imediata das fotos e restrições geográficas. Porém, a página consultada é material comercial/explicativo e não constitui, por si só, documentação técnica de uma API pública. A integração deve permanecer desabilitada até obter documentação, autenticação, contrato, política de tratamento, endpoint, limites e autorização para uso de imagens de clientes.

## Conclusão de integração

A primeira integração segura deve usar `WEB_DETECTION` do Google Cloud Vision, com chave/credencial configurada pelo operador, retenção mínima e revisão humana. Google Lens deve ficar como `MANUAL`, por não haver uma API oficial Lens validada. PimEyes e ClientsOSINT também devem ficar como `MANUAL` ou `REQUIRES_CONFIGURATION` até existir um contrato/API oficial verificável; não devem ser acessados por automação de navegador, scraping, reverse engineering ou proxies de terceiros.
