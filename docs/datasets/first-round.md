# Aceitação da primeira rodada de dados reais

> Registro histórico. O schema `comcat` descrito aqui foi removido em 29/12/2026, e os dados estão em `comcat_full`. [Dicionário atual](comcat.md)

O checkout local foi preparado em 27 de novembro de 2026. O PostgreSQL 17.12 atende os oito domínios sintéticos em `small`, o ComCat e o catálogo do Argo. O NYC TLC usa consultas DuckDB sobre os Parquet originais. Os perfis oceânicos continuam nos NetCDF fornecidos pelo GDAC. [Operação e acesso](operations.md)

| Fonte e recorte | Registros e estruturas | PostgreSQL com índices (bytes) | Arquivos de estudo (bytes) | Insumos guardados para procedência (bytes) |
|---|---|---:|---:|---:|
| [ComCat](comcat.md), sismos globais de 2020–2024, magnitude ≥4,5 | 37.274 eventos e uma linha de manifesto, em duas tabelas | 11.354.112 | 0 | 6.907.384 em cinco CSVs |
| [NYC TLC](tlc.md), Yellow Taxi 2024 | 41.169.720 registros e 265 zonas, em duas views locais | 0 | 693.014.044 em 12 Parquet e um CSV | 0 |
| [Core Argo](argo.md), Atlântico Sul 2024 | 7.919 perfis, 301 flutuadores e 5.627.580 níveis de pressão preenchidos. Duas tabelas de catálogo | 2.490.368 | 2.447.063.468 em 301 NetCDF | 59.210.905 no índice compactado |

O conjunto de dados persistente ativo ocupa aproximadamente **3,24 GB**, incluindo 36,46 MB no banco PostgreSQL completo com os dados sintéticos e 3,21 GB no diretório de snapshots com os manifestos. Dados de procedência também estão incluídos nesse total. O ambiente Python ocupa cerca de 0,82 GB. Na medição do contêiner de estudo, o WAL ocupava 49.164 KiB. O volume legado separado ocupava 409.924 KiB. Esses três valores ficam fora do total de dados ativos. Os picos de carga sintética foram medidos separadamente. [Lote 10](../verification.md#lote-10--aceitação-do-conjunto-completo)

| Domínio real | Fundamentos | Investigação | Avançado | Especialista | Só SQL | Híbrido | Livre |
|---|---:|---:|---:|---:|---:|---:|---:|
| ComCat | 1 | 2 | 1 | 0 | 3 | 1 | 0 |
| NYC TLC | 1 | 2 | 1 | 0 | 3 | 1 | 0 |
| Argo | 1 | 1 | 1 | 1 | 1 | 2 | 1 |
| **Total novo** | **3** | **5** | **3** | **1** | **7** | **4** | **1** |

Os 162 enunciados ativos somam 97 só SQL, 49 híbridos e 16 livres. [Desafios reais](../../challenges/real/README.md) · [Desafios sintéticos](../../challenges/README.md)

## Verificações executadas

- A Fase 1 passou nos quatro testes unitários, na integração, nas oito suítes por domínio e na campanha conjunta dos três perfis. [Evidências do lote 10](../verification.md#lote-10--aceitação-do-conjunto-completo)
- A primeira rodada passou em `unshare -Urn .venv/bin/python tests/real_data_acceptance.py`. A execução usou os três snapshots locais, conferiu pré-requisitos dos enunciados e demonstrou repetição sem troca da carga. Uma chave duplicada no PostgreSQL e uma zona duplicada no DuckDB foram rejeitadas em ambientes descartáveis, preservando as versões anteriores.
- Um kernel Jupyter iniciado em `workspace/`, com acesso apenas ao loopback e ao socket local do Docker, abriu PostgreSQL, DuckDB e um perfil NetCDF. A conexão TCP ao PostgreSQL local também foi conferida separadamente com psycopg.

Os registros de teste estão em `workspace/acceptance/`. O ambiente foi conferido com Python 3.13, DuckDB 2.0.1, netCDF4 1.7.5.1.post1 e Xarray 2026.9.0. As versões do conjunto completo estão no [lockfile](../../uv.lock).

Para começar, execute `python3 lab.py up` e `python3 lab.py sql`. Para a sessão científica, use `.venv/bin/jupyter lab`. [Comandos e dicionários](operations.md)

## Escopo dos dados

Os snapshots registram as respostas e os arquivos disponíveis no instante da aquisição. O ComCat conserva a atualização mais recente retornada por evento. O NYC TLC preserva anomalias de origem e usa categorias especiais do cadastro de zonas. O Argo usa a amostra definida pelo índice e mantém os arquivos multiciclo disponíveis para inspeção. Cada painel temporal depende da cobertura do recorte. As investigações e a interpretação ficam a cargo do estudante.

As 33 fontes fora desta rodada estão no [catálogo permanente](README.md), que registra também as cargas posteriores. A sequência sugerida e o escopo do próximo lote estão em [Próximas etapas](../proximas-etapas.md).
