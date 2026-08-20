import os

# A suíte exercita recursos existentes sem depender de uma licença comercial.
# Em produção, a omissão dessa variável mantém a cobrança habilitada por padrão.
os.environ["ZEUS_PREMIUM_ENFORCEMENT"] = "false"
