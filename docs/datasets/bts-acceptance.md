# Aceitação do BTS Airline On-Time Performance · 28 de novembro de 2026

> Registro histórico do recorte de Chicago. Em 29/12/2026, `bts_flights` passou a ter os voos de todo o país. [Dicionário atual](bts.md)

O recorte instalado reúne **58.622 partidas programadas** de Chicago O’Hare (`ORD`) e Midway (`MDW`), nos 31 dias de janeiro e de julho de 2024. Abrange 13 transportadoras operadoras, 165 destinos e 238 pares direcionais de aeroportos. Há 2.655 cancelamentos e 242 desvios. Dos desviados, 209 chegaram ao destino previsto e tiveram atraso de chegada registrado. [Dicionário e condições de uso](bts.md) · [Desafios de aviação](../../challenges/real/README.md#aviação--bts-airline-on-time-performance)

| Mês de 2024 | Origem | Voos programados | Transportadoras | Destinos | Cancelamentos | Desvios | Desvios que chegaram ao destino previsto |
|---|---|---:|---:|---:|---:|---:|---:|
| Janeiro | MDW | 5.886 | 5 | 73 | 491 | 10 | 6 |
| Janeiro | ORD | 20.321 | 12 | 141 | 1.420 | 85 | 64 |
| Julho | MDW | 7.884 | 5 | 79 | 104 | 39 | 37 |
| Julho | ORD | 24.531 | 12 | 153 | 640 | 108 | 102 |

Os arquivos nacionais têm 547.271 registros e 334 aeroportos de origem em janeiro, e 634.613 registros e 342 aeroportos de origem em julho. Ambos têm 15 transportadoras. A comparação por rota e transportadora encontrou 38 combinações em Midway e 115 em O’Hare com pelo menos 50 chegadas elegíveis em cada mês. Os dois aeroportos têm os motivos de cancelamento A, B e C em ambos os meses. A conferência também identificou 87 cancelamentos com atraso de partida registrado, 4 horários de saída e 23 de chegada iguais a `2400`. O recorte cobre dois meses e dois aeroportos de origem. Inferências sobre sazonalidade, causas de atrasos ou o desempenho nacional exigem cobertura adicional.

## Aquisição e espaço

Os GETs funcionaram sem credenciais nos dois ZIPs do produto **Reporting Carrier On-Time Performance**. O manifesto registra as URLs, o ano 2024, os meses 1 e 7, as origens MDW e ORD, o instante da aquisição (`2026-11-28T15:40:04+00:00`) e os cabeçalhos de procedência. O servidor anunciou os mesmos tamanhos medidos após a transferência. O sistema de arquivos tinha 921 GiB disponíveis antes do download. [Índice oficial](https://www.transtats.bts.gov/PREZIP/)

| Componente | Bytes | SHA-256 |
|---|---:|---|
| [ZIP de janeiro](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_1.zip) | 27.573.265 | `fe089b45523f9d4ac0ccd0e176a543d274e914ee5ae5bd384dbaafc7dc06ebfd` |
| [ZIP de julho](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_7.zip) | 34.427.174 | `4d992fee134137b3fa43094d7e8cf4a8e6feaa6a422cffb4063f1ed6c7f3f731` |
| Parquet com 20 campos | 677.471 | `7517173c95617999497e8cc8f042a0a660acafdc114f7b9d44b8a8a7510ce278` |
| Manifesto e ponteiro | 1.308 | |
| **Total persistente em arquivos** | **62.679.218** | |

O identificador instalado é `771f81e752eb2680dbb4dd69a90b390b5993adfa80740c58d7bb287846fdee56`. Os arquivos de janeiro e julho têm `Last-Modified` de 11 de abril e 27 de setembro de 2024, respectivamente. O dicionário `readme.html` encontrado dentro de cada ZIP tem 12.152 bytes e o mesmo SHA-256, `0ba795b87d903d1b556ea93c19924cab0d240deb478e53a2f551b37ea6686867`.

A preparação lê os ZIPs em fluxo. O CSV filtrado ocupa 5.690.815 bytes. A soma dele com o Parquet candidato chega a 6.368.286 bytes antes da publicação. A validação de referência extrai um CSV nacional por vez e usa até 287.485.513 bytes temporários nessa etapa. A reprodução em diretório descartável mantém cópias próprias dos ZIPs e do Parquet. Os tamanhos descrevem arquivos em disco, com memória de processo fora da medição. O lote usa DuckDB em memória e mantém apenas ZIPs, Parquet e metadados na instalação. A preparação gera 0 bytes de WAL PostgreSQL e 0 bytes de backups.

## Validação independente

A instalação filtrou os CSVs com o leitor padrão do Python e tipou a projeção no DuckDB 2.0.1. A conferência offline abriu separadamente os CSVs nacionais com Polars 2.2.0, verificou as contagens de origem e comparou todos os 58.622 registros e 20 campos com o Parquet. O SHA-256 da projeção canônica é `6a9815a0a44580dc90210d06475d4a934b5a733a5199fed306468205ea7424b7`. A assinatura usa CSV UTF-8 sem cabeçalho, com fim de linha LF, em ordem de mês e posição no CSV de origem. O primeiro campo é a posição, nulos ficam vazios e minutos e indicadores são escritos como inteiros. [Teste de referência](../../tests/real_data_acceptance.py)

Em diretório descartável, a preparação reproduziu o SHA-256 do Parquet. Repetir a carga preservou o ponteiro publicado. Uma tentativa com ZIP alterado e manifesto próprio preservou a publicação anterior. A validação também rejeitou um Parquet com a mesma contagem de registros e indicadores de cancelamento invertidos. A consulta de cinco linhas do dicionário passou no mesmo ambiente offline.

A suíte integrada passou com `unshare -Urn .venv/bin/python tests/real_data_acceptance.py`. A execução validou as dez fontes reais instaladas e a integridade dos oito domínios sintéticos. Os quatro testes unitários dos geradores passaram. Os índices conferiram 150 desafios sintéticos e 40 reais. [Comandos de operação](operations.md#verificar-as-fontes-instaladas)
