# Aceitação EIA-930 · Ano operacional de 2024

Fonte: U.S. Energy Information Administration, Hourly Electric Grid Monitor, Form EIA-930. A coleta de 27 de novembro de 2026 usou os quatro CSVs oficiais publicados para os dois semestres de 2024. A janela foi definida pela data operacional de cada autoridade. O snapshot anual tem identificador `5555fe3e0e18821f4843c206bb8cb89a419b222f6b2ff2ec6e137380c7ff8d1f`. O manifesto local e o manifesto publicado no PostgreSQL registram URLs, cabeçalhos HTTP de revisão, parâmetros, tamanhos e checksums. [Documentação da EIA](https://www.eia.gov/electricity/930-content/about.html) · [Dicionário](eia930.md)

| CSV oficial | Registros | Bytes | SHA-256 |
|---|---:|---:|---|
| [Balanço · jan–jun](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2024_Jan_Jun.csv) | 266.398 | 41.742.812 | `26768c495c3ba987e29d79df2e40d4e741f9dbcff086f53c12ff774465756a10` |
| [Balanço · jul–dez](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2024_Jul_Dec.csv) | 269.426 | 47.928.993 | `a602a8e577cfdd2fa3083413eaa4dd8ba7f0d2b26a2986f8f6d22917465ea49f` |
| [Intercâmbio · jan–jun](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_INTERCHANGE_2024_Jan_Jun.csv) | 1.288.326 | 101.399.174 | `990b1994234922a06eb1f9ce55503db402ab916af8455e2dfbb020155f12681d` |
| [Intercâmbio · jul–dez](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_INTERCHANGE_2024_Jul_Dec.csv) | 1.302.954 | 102.557.967 | `bb6570c3297103701d23b7907f2beee30755c41c08a1c27842c75c963df29548` |
| **Total** | **3.127.104** | **293.628.946** | |

## Cobertura e lacunas

- A inspeção inicial em DuckDB confirmou 182 datas operacionais, 61 autoridades informantes e nenhuma chave duplicada nos dois arquivos de janeiro a junho. A inspeção dos dois semestres confirmou 366 datas e unicidade das chaves do ano.
- A carga anual tem 535.824 linhas de balanço e 2.591.280 de intercâmbio. As 61 autoridades têm 8.784 horas UTC consecutivas no balanço, com início e fim definidos pelo calendário de operação de cada uma. O intercâmbio contém 295 pares direcionais e 69 códigos de contraparte. Cada registro de intercâmbio encontra o balanço da autoridade informante na mesma hora e com o mesmo calendário reportado.
- Na fotografia carregada, faltam 70.746 observações de demanda reportada, 71.278 previsões e 12.391 medidas de intercâmbio. Os registros conservam os campos nulos. Dias de 23 e 25 horas civis, categorias de geração diferentes por semestre e divergências entre relatos bilaterais aparecem no recorte.
- Quatro enunciados foram incluídos, três só SQL e um híbrido. O laboratório chega a **166 desafios**, sendo 150 sintéticos e 16 reais. [Catálogo de desafios reais](../../challenges/real/README.md)

## Espaço

| Medição | Bytes |
|---|---:|
| Tabela de balanço com índices | 104.497.152 |
| Tabela de intercâmbio com índices | 376.315.904 |
| Tabela do manifesto com índices | 32.768 |
| **Total do schema EIA-930** | **480.845.824** |
| Snapshot anual, com manifesto e entradas de diretório | 293.630.906 |
| Snapshot adicional de inspeção de jan–jun | 143.143.086 |

O conjunto completo ocupa cerca de **4,16 GB** entre o banco de estudo e o diretório `data/`, incluindo o snapshot adicional de inspeção. A referência de persistência do projeto é de aproximadamente 60 GB. Ambiente Python, volume legado e WAL ficam fora dessa soma.

| Medição fora da persistência dos dados | Bytes |
|---|---:|
| Arquivo temporário local para alimentar o PostgreSQL na repetição da carga | 293.637.217 |
| Pico amostrado de relações e arquivos de trabalho temporários do PostgreSQL durante a aceitação | 654.663.680 |
| Diretório de WAL do banco de estudo durante a aceitação | 922.759.168 |
| Backups gerados neste lote | 0 |

## Verificações

O carregador valida checksums, procedência, esquema do CSV, tipos, chaves e cobertura de datas de cada partição antes de substituir as duas tabelas e publicar o manifesto em uma transação. A validação compara todas as linhas tipadas, por chave, com o conteúdo publicado. A suíte também compara contagens, datas, autoridades, nulos, totais e limites UTC com uma leitura independente dos quatro CSVs em DuckDB. Os pré-requisitos dos enunciados foram conferidos por SQL. [Suíte de aceitação](../../tests/real_data_acceptance.py)

A primeira publicação anual e a suíte completa passaram em 27 de novembro de 2026, no PostgreSQL 17.12, com a rede externa isolada por `unshare -Urn`. A repetição do snapshot preservou o instante de publicação e os dados. Uma falha provocada ao inserir intercâmbio, depois da inserção de balanço, preservou as duas tabelas e o manifesto anteriores em um projeto Compose descartável. O mesmo teste usou CSVs com quebras de linha CRLF.

A suíte confirmou a coexistência com o ComCat, o NYC TLC, o Core Argo e os oito domínios sintéticos do ambiente de estudo. Os quatro testes unitários dos geradores sintéticos também passaram. [Como repetir a aceitação](operations.md#verificar-as-fontes-instaladas)
