# Componentes open source avaliados para o ZEUS

## ImageHash

Repositório: https://github.com/JohannesBuchner/imagehash

A biblioteca ImageHash possui BSD-2-Clause e implementa average hash, perceptual hash, difference hash, wavelet hash, color hash e crop-resistant hash. Ela calcula fingerprints perceptuais para comparar imagens que sofreram compressão ou pequenas transformações; não é um índice da web e deve operar apenas sobre o corpus autorizado local.

## pHash

Site oficial: https://www.phash.org/

O pHash é uma biblioteca open source de hashes perceptuais sob GPLv3, com API C/C++. É uma alternativa de maior desempenho, mas exige revisão da compatibilidade da licença e mais esforço de empacotamento no Windows.

## Maigret

Repositório: https://github.com/soxoj/maigret

O Maigret é MIT-licensed e pesquisa usernames em páginas públicas. A documentação também descreve recursos de proxy, Tor, bypass de bloqueios e CAPTCHA; esses recursos não podem ser habilitados no ZEUS. A integração segura deve usar allowlist, baixa concorrência, páginas públicas e resultados REQUIRES_REVIEW.

## SpiderFoot

Repositório: https://github.com/smicallef/spiderfoot

O SpiderFoot é MIT-licensed e possui muitos módulos de OSINT e correlação. Por ter escopo amplo, deve ser opcional e isolado no ZEUS, sem módulos ofensivos, scraping não autorizado ou acesso a áreas privadas.

## Milvus

Repositório: https://github.com/milvus-io/milvus

Milvus é Apache-2.0 e suporta pesquisa vetorial de imagens e outros dados; o projeto documenta Milvus Lite para uso local por Python. Deve ser considerado apenas como etapa posterior, após validar compatibilidade com o Windows 11 e manter o SQLite como fonte de verdade.

## CompreFace e InsightFace

CompreFace: https://github.com/exadel-inc/CompreFace

InsightFace: https://github.com/deepinsight/insightface

Esses projetos podem fazer detecção ou comparação facial local, mas não fornecem o índice web do PimEyes. CompreFace é orientado a Docker Desktop. InsightFace possui código open source, mas os modelos pré-treinados têm condições próprias de licenciamento. Nenhum deles deve confirmar automaticamente que uma pessoa é titular de um perfil.

## Decisão para o ZEUS

A primeira implantação utiliza ImageHash/Pillow e SQLite para comparação local de imagens autorizadas. O Google Cloud Vision Web Detection continua sendo o adaptador externo opcional para referências públicas. Maigret pode ser integrado posteriormente em modo restrito; SpiderFoot, CompreFace, InsightFace e Milvus não são dependências obrigatórias da implantação Windows atual.
