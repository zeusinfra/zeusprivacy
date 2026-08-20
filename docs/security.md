# Segurança e Privacy by Design

O ZEUS mantém a API em localhost, usa SQLAlchemy parametrizado, valida payloads com Pydantic, armazena artefatos em diretórios controlados e evita segredos no banco e nos logs. O conteúdo capturado é limitado por tamanho e a evidência recebe SHA-256 para verificação posterior.

A operação deve ser autorizada pelo titular, organização ou responsável legítimo. O sistema pode consultar dados públicos e APIs oficiais configuradas, mas não coleta credenciais, não usa credential stuffing, não faz phishing, não explora falhas e não contorna mecanismos de segurança. Login, CAPTCHA, 2FA, anti-bot e verificação de identidade interrompem o fluxo automático.

Backups locais não incluem tokens ou senhas. O operador deve proteger o computador, o diretório do projeto e os arquivos de backup com os controles do Windows. A criptografia de dados sensíveis deve usar bibliotecas consolidadas e nunca uma implementação caseira; a integração de secrets do Windows permanece opt-in.

A exclusão de um cliente remove os dados operacionais associados. O audit log mantém somente o mínimo necessário para registrar o evento. A segregação por `client_id` e `case_id` é obrigatória em toda consulta que manipule dados de titulares.
