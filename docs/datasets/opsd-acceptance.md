# Aceitação do Open Power System Data · 28 de novembro de 2026

O recorte do pacote **Time Series 2020-10-06** tem **26.280 registros** horários de carga, geração solar, geração eólica e preço. São 8.760 horas distintas por zona ao longo do calendário civil de 2019 em Alemanha–Luxemburgo, Dinamarca Ocidental e Dinamarca Oriental. A grade em UTC é contínua nas três zonas. [Dicionário e acesso offline](opsd.md) · [Versão do OPSD](https://doi.org/10.25832/time_series/2020-10-06)

| Zona | Horas esperadas | Carga informada | Solar informada | Eólica informada | Preço informado | Quatro séries preenchidas |
|---|---:|---:|---:|---:|---:|---:|
| Alemanha–Luxemburgo | 8.760 | 8.740 | 8.760 | 8.760 | 8.758 | 8.740 |
| Dinamarca Ocidental | 8.760 | 8.760 | 8.760 | 8.760 | 8.758 | 8.758 |
| Dinamarca Oriental | 8.760 | 8.760 | 8.760 | 8.760 | 8.758 | 8.758 |

As três zonas compartilham 8.758 horas com preço informado e 8.740 horas com as quatro séries preenchidas simultaneamente. Há empates e lideranças isoladas no maior preço simultâneo, além de episódios de preços negativos em todas as zonas. As lacunas de carga se concentram entre janeiro e março em Alemanha–Luxemburgo. Na transição de março, cada zona tem 23 horas de entrega e Alemanha–Luxemburgo tem carga em 20 delas. Na transição de outubro, as 25 horas de entrega têm carga informada nas três zonas e correspondem a 24 indicações distintas no relógio local. Esses casos sustentam os quatro enunciados do lote. [Desafios PS01–PS04](../../challenges/real/README.md#energia-elétrica--open-power-system-data)

## Acesso, procedência e espaço

O catálogo oferece um ZIP de aproximadamente 277 MB e variações em CSV, XLSX e SQLite. O carregamento usou apenas o CSV `time_series_60min_singleindex.csv` e `datapackage.json`, ambos via HTTPS público. O CSV original tem 50.401 registros e 300 campos. Os metadados do provedor publicam o tamanho e o SHA-256 do CSV. O manifesto local fixa também a integridade do JSON, a resolução de 60 minutos, as três zonas e o intervalo UTC de `2018-12-31T23:00:00Z` inclusivo até `2019-12-31T23:00:00Z` exclusivo. [Catálogo da versão](https://data.open-power-system-data.org/time_series/2020-10-06) · [Metadados oficiais](https://data.open-power-system-data.org/time_series/2020-10-06/datapackage.json)

O pacote solicita atribuição ao OPSD e aponta a ENTSO-E Transparency Platform como fonte dos dados primários. O `datapackage.json` da versão veio sem declaração de licença. A ENTSO-E aplica CC BY 4.0 às categorias da sua lista de reuso e mantém termos próprios para os demais dados. As condições para redistribuir as séries selecionadas ficam pendentes de confirmação com os titulares. A instalação é para estudo local e guarda o CSV e o Parquet em `data/`, ignorado pelo Git. [Atribuição do OPSD](https://data.open-power-system-data.org/time_series/2020-10-06/README.md) · [Termos da ENTSO-E](https://transparencyplatform.zendesk.com/hc/en-us/articles/40921911218961-Legal-Terms-and-Conditions) · [Lista de reuso](https://transparencyplatform.zendesk.com/hc/article_attachments/40921869379729)

O manifesto do snapshot `11ad9403884736f8a64679a79113451aab67a9e7d12017fa8a3b69af0437fb86` registra a aquisição de 28/11/2026 às 13h16 no horário de Fortaleza, com URLs, checksums e cabeçalhos disponíveis.

| Componente | Bytes | SHA-256 |
|---|---:|---|
| CSV horário oficial | 130.339.665 | `6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8` |
| Metadados oficiais | 303.438 | `2f4b7ae48e1352deb1991728e013fe42e742af5e81a5140d87185e470cd0ac36` |
| Parquet com oito campos | 380.512 | `809160c3e80561cd2d5d575ea761240be0f0ec8a2dd37ce0ff7e981df93d9c68` |
| Manifesto e ponteiro | 1.237 | |
| **Total lógico persistido** | **131.024.852** | |

Antes da aquisição havia 921 GiB disponíveis no sistema de arquivos do laboratório e 7,8 GiB em `/tmp`. O download ocupou 130.644.275 bytes incluindo seu manifesto no diretório temporário de aquisição, que passou a ser o snapshot definitivo. A preparação leu o CSV diretamente e escreveu um Parquet candidato de 380.512 bytes. O maior uso temporário observado na aceitação isolada foi de 262.080.264 bytes, amostrado a cada 20 ms e incluindo cópias para os testes de falha. A medição exclui memória de processo. A carga OPSD gerou 0 bytes de WAL PostgreSQL e 0 bytes de backups.

## Validação independente

O DuckDB 2.0.1 filtrou o CSV, tipou os valores e gravou o Parquet. A aceitação leu o CSV separadamente com a biblioteca padrão do Python, filtrou pelo ano no horário de origem e comparou todos os oito campos dos 26.280 registros, inclusive nulos e valores negativos. O teste usou `zoneinfo` para conferir os deslocamentos em todas as horas e confirmou as unidades nos metadados oficiais. O preço usa EUR/MWh conforme a especificação da ENTSO-E. [Especificação de preços](https://transparencyplatform.zendesk.com/hc/en-us/articles/16647234190100-Energy-Prices-12-1-D)

```bash
unshare -Urn .venv/bin/python tests/opsd_acceptance.py
```

A reprodução em diretório descartável gerou o mesmo checksum de Parquet. A repetição preservou o ponteiro. O teste rejeitou metadados alterados com manifesto próprio e detectou preços alterados em um Parquet com a mesma estrutura e contagem. O exemplo do dicionário também foi executado em namespace sem rede. Os quatro testes unitários dos geradores passaram. Os índices conferiram 150 desafios sintéticos e 52 reais.

A suíte integrada passou com `unshare -Urn .venv/bin/python tests/real_data_acceptance.py`. Ela verificou as 13 fontes reais, a integridade e os cenários dos oito domínios sintéticos e os caminhos de falha em ambientes descartáveis. [Comandos de operação](operations.md#verificar-as-fontes-instaladas)

Os resultados descrevem o mercado e as medições publicadas nas três zonas em 2019. O recorte cobre duas fontes de geração, usa a resolução horária publicada pelo OPSD e preserva ausências de origem.
