# Precisão visual local sem API proprietária

## Limite técnico

Nenhum componente local fornece o índice web proprietário do Google Lens ou PimEyes. O ganho de precisão sem API externa deve ocorrer dentro do corpus autorizado e das evidências públicas importadas para o ZEUS.

## Opções avaliadas

O [OpenAI CLIP](https://github.com/openai/CLIP) possui código MIT e gera embeddings de imagem localmente, mas requer PyTorch, torchvision e um checkpoint que precisa ser baixado ou distribuído localmente. O [OpenCLIP](https://github.com/mlfoundations/open_clip) oferece mais modelos e inferência local, porém as licenças dos pesos variam; o próprio catálogo informa, por exemplo, pesos MIT, Apache-2.0 e CC-BY-NC. O projeto também exige uma pilha PyTorch mais pesada e a compatibilidade precisa ser validada na versão Python do Windows.

Por esse motivo, embeddings locais devem ser opcionais, com modelo e licença registrados no operador, e nunca podem ser uma dependência obrigatória da instalação. A camada padrão do ZEUS deve continuar usando Pillow e hashes perceptuais locais, sem download silencioso de modelos.

## Score multimodal padrão

A comparação local será composta por SHA-256 para duplicata exata, pHash global, dHash, wHash, colorhash e hashes de regiões/crops. O score final deve indicar similaridade técnica, não probabilidade de identidade. A recomendação é exibir a decomposição do score e manter um limiar conservador:

| Sinal | Papel | Peso recomendado |
|---|---|---:|
| SHA-256 | Duplicata byte a byte | Atalho para 100% |
| pHash global | Estrutura visual geral | 30% |
| Melhor correspondência entre regiões | Recorte, bordas e crop | 30% |
| dHash/wHash | Contornos e luminância | 20% |
| Colorhash | Distribuição cromática | 10% |
| Embedding local opcional | Similaridade semântica/visual | 10% |

O score deve ser acompanhado por `EXACT_DUPLICATE`, `HIGH_TECHNICAL_SIMILARITY`, `POSSIBLE_SIMILARITY` ou `NO_TECHNICAL_MATCH`. Nenhuma dessas classes autoriza confirmação automática da pessoa ou remoção externa.

## Referências

[1]: https://github.com/openai/CLIP "OpenAI CLIP"
[2]: https://github.com/mlfoundations/open_clip "OpenCLIP"
[3]: https://github.com/mlfoundations/open_clip/blob/main/docs/PRETRAINED.md "OpenCLIP pretrained model details and licenses"
