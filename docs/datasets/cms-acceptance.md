# Aceitação do CMS Open Payments · 28 de novembro de 2026

O recorte local de **General Payments** cobre os 12 meses do ano de programa 2024 no estado de Vermont, conforme o endereço profissional principal do recebedor. São **2.570 registros** e **2.580 pagamentos declarados** em seis registros que agregam mais de um pagamento e 2.564 registros individuais. Os valores somam **US$ 1.465.949,74** e vão de US$ 0,01 a US$ 82.719,06 por registro. Há 277 fabricantes ou organizações de compras em grupo que pagaram, 13 naturezas e duas formas de pagamento. A primeira data declarada é 02/01/2024 e a última é 31/12/2024, com atividade em 321 dias. [Dicionário e acesso local](cms.md) · [Desafios](../../challenges/real/README.md#pagamentos-na-saúde--cms-open-payments)

| Tipo de recebedor | Registros | Entidades pagadoras distintas | Meses com registros |
|---|---:|---:|---:|
| Médicos | 2.120 | 253 | 12 |
| Profissionais de saúde não médicos | 422 | 88 | 12 |
| Hospitais de ensino | 28 | 21 | 11 |

Há 533 perfis profissionais e dois hospitais. Todo registro identifica o recebedor em um desses dois grupos de identificadores. Os 28 registros hospitalares têm perfil profissional e tipo de prática nulos. Nos outros 2.542, o identificador de hospital é nulo. Contagens de pagadores por grupo podem incluir as mesmas entidades.

A republicação de 30/06/2026 marcou 2.287 registros como republicados sem mudança, 155 como alterados e 128 como novos. Quatro naturezas com pelo menos 20 registros apresentam os três estados. Todos os registros do recorte têm `No` nos indicadores de contestação e solicitação de adiamento. O snapshot preserva a classificação divulgada pelo CMS e cobre uma única versão. Para recuperar valores anteriores ou investigar exclusões, seriam necessários arquivos de outras publicações.

## Acesso, procedência e espaço

O CMS oferece acesso público. A página de downloads informa **1,2 GB** para o ZIP completo de 2024. Na tabela 4 da metodologia de junho de 2026, o CSV nacional de General Payments tem **15.498.687 linhas, 91 campos e 8,4 GB**. Um pedido de cabeçalho ao CSV nacional retornou HTTP 200 sem tamanho anunciado. A aquisição do recorte usou o CSV filtrado e as páginas JSON da API. [Downloads do CMS](https://openpaymentsdata.cms.gov/datasets/download) · [Metodologia do CMS](https://www.cms.gov/files/document/methodology-data-dictionary-document.pdf)

O snapshot `fa122fd8946675f58ede4a4fe130cfcdade9e96497b1056fbe2fc8df5581d29a` foi adquirido em 28/11/2026 às 12h52 no horário de Fortaleza. A consulta seleciona `recipient_state = VT` no dataset de 2024, projeta 19 campos e solicita ordenação por identificador do registro. Cada página JSON informa a contagem total e traz até 500 registros. O manifesto registra URLs completas, parâmetros, tamanhos, SHA-256 e cabeçalhos fornecidos pelo servidor. Os metadados do CMS apontam para as condições federais de uso de obras governamentais. [Metadados oficiais](https://openpaymentsdata.cms.gov/api/1/metastore/schemas/dataset/items/e6b17c6a-2534-4207-a4a1-6746a14911ff) · [Condições de uso](https://www.usa.gov/government-copyright)

| Componente | Bytes | SHA-256 |
|---|---:|---|
| CSV filtrado | 560.974 | `fa9f1fc0d0920d39898351754c95d38124f27da5b6ef690fef938c3246afc0c9` |
| Metadados da fonte | 1.958 | `ee68b718356ef2ecfec61a1ede51d7e1c5d5609e32e3e5587e713b029a92b374` |
| Dicionário oficial | 33.238 | `11bbdd7362cac68fb4e167f106ca9dfbffe4bee48773b51703f5bf4d7e63a649` |
| Página JSON 0 | 434.322 | `17f75e121e34a456cae7f00cedd5eabcdae55b1f587f2f3da1a82786c0c5f9dd` |
| Página JSON 500 | 426.189 | `26f10242d1742105c5c074c15bcb07c8c67884670751f56733d88c9fa87ef0ba` |
| Página JSON 1000 | 424.926 | `3a4feaa31c20e6a19d87956e881e814c6163094734e9456c947eb94503c718c1` |
| Página JSON 1500 | 425.681 | `c96b58521a33b9bc92e21b4c61cc29c5ce273a5309054a909e8382b5f35158e4` |
| Página JSON 2000 | 424.652 | `58ab5417955a6aadde07762e263379f16036e3a493405a78914335e872f1c172` |
| Página JSON 2500 | 60.534 | `b6e3437df65b9df3a71236f5b891979f0f3ed6e5574fa0e108884bb9ff034b1e` |
| Parquet de 19 campos | 38.270 | `1b6cb5bbf454cf58f1f1ba53370cf4c56af4c40f63ba23f07bd2ca0012a0b6d3` |
| Manifesto e ponteiro | 11.478 | |
| **Total persistido** | **2.842.222** | |

Antes da aquisição, havia 921 GiB disponíveis no sistema de arquivos do laboratório e 7,8 GiB em `/tmp`. Os arquivos temporários do piloto somaram 2.793.085 bytes em `/tmp`. A transferência usa um diretório provisório que se torna o snapshot de 2.803.887 bytes com o manifesto. A preparação escreve um Parquet candidato de 38.270 bytes no mesmo sistema de arquivos e o publica por renomeação. Na reprodução, os testes criam cópias em diretório descartável. Os tamanhos são lógicos, com memória de processo fora da medição. A carga CMS gerou 0 bytes de WAL PostgreSQL e 0 bytes de backups.

## Validação independente

O DuckDB 2.0.1 leu o CSV, tipou a projeção e gravou o Parquet. A conferência offline usou o leitor CSV do Python, comparou todos os campos brutos com a concatenação das seis páginas JSON oficiais e comparou todos os 19 campos tipados dos 2.570 registros com o conteúdo publicado. Ela também conferiu a cobertura dos desafios. [Teste do CMS](../../tests/cms_acceptance.py)

A reprodução em diretório descartável gerou o mesmo SHA-256 do Parquet. A repetição preservou o ponteiro ativo. Um CSV modificado com manifesto próprio foi rejeitado antes de publicar e a validação detectou um Parquet com valores em dólares alterados e a mesma contagem de linhas. A consulta de cinco linhas do dicionário também passou no ambiente sem rede.

```bash
unshare -Urn .venv/bin/python tests/cms_acceptance.py
```

A suíte integrada passou com `unshare -Urn .venv/bin/python tests/real_data_acceptance.py` após a retomada do Docker Desktop e do contêiner de estudos no volume existente. Ela verificou as onze fontes reais instaladas e a integridade dos oito domínios sintéticos. Os quatro testes unitários dos geradores passaram. Os índices conferiram 150 desafios sintéticos e 44 reais. [Comandos de operação](operations.md#verificar-as-fontes-instaladas)
