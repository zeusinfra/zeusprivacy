# Assinatura do pacote Windows

O workflow **Pacote Windows assinado** é acionado quando um release é publicado ou manualmente por `workflow_dispatch`. Ele valida o backend e o frontend em um runner Windows, produz um arquivo ZIP sem banco, evidências, relatórios, cache, dependências instaladas ou arquivos de ambiente, calcula o SHA-256 do ZIP e publica três ativos no release.

| Ativo | Finalidade |
|---|---|
| `ZEUS-Privacy-Intelligence-<tag>-windows.zip` | Código-fonte e scripts de instalação do pacote Windows. |
| `.manifest.json` | Nome, tag, commit e SHA-256 do pacote. |
| `.manifest.json.p7s` | Assinatura CMS destacada do manifesto de integridade. |

O ZIP não é um formato que receba assinatura Authenticode diretamente. Por isso, a integridade do pacote é verificada pelo manifesto SHA-256 e a autenticidade do manifesto é garantida pela assinatura CMS. O certificado exigido deve ter chave privada e a finalidade **Code Signing**.

## Segredos obrigatórios do repositório

Configure os segredos de Actions em **Settings → Secrets and variables → Actions** antes de publicar o próximo release.

| Segredo | Formato |
|---|---|
| `WINDOWS_SIGNING_CERTIFICATE_PFX_BASE64` | Conteúdo completo do certificado PFX codificado em Base64, em uma única linha. |
| `WINDOWS_SIGNING_CERTIFICATE_PASSWORD` | Senha que protege o arquivo PFX. |

Para gerar o valor Base64 localmente no PowerShell, sem enviar o certificado ao repositório:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\caminho\certificado.pfx"))
```

O workflow interrompe a execução se os segredos não existirem, se o certificado não tiver chave privada ou se não possuir a extensão de Code Signing. Essa falha intencional impede a publicação de um pacote sem assinatura.

## Verificação pelo destinatário

Após baixar os três ativos do release, calcule o hash local do ZIP e compare-o com `sha256` do manifesto:

```powershell
Get-FileHash .\ZEUS-Privacy-Intelligence-vX.Y.Z-windows.zip -Algorithm SHA256
Get-Content .\ZEUS-Privacy-Intelligence-vX.Y.Z-windows.zip.manifest.json
```

A validação da assinatura CMS pode ser feita com ferramentas corporativas que suportem PKCS#7/CMS e a cadeia do certificado de assinatura. Antes de distribuir o software, valide a cadeia de confiança do certificado conforme a política da organização.
