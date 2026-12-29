# Inventário de schemas e fontes

Levantamento de 06/12/2026 do PostgreSQL `sql_lab` (projeto `sql-lab-study`, porta 5502), dos snapshots em `data/` e dos desafios. Os tamanhos incluem índices e as linhas vêm de estatísticas aproximadas. **Nenhum banco foi alterado.** A coluna "Proposta" é sugestão para decisão, não ação executada. **Atualização de 29/12/2026:** `ghcn`, `mrts` e `comcat` foram removidos, e as linhas de `ghcn_br`, `mrts_full`, `comcat_full` e `nhtsa` refletem o estado atual.

## Domínios sintéticos

Gerados por `seeds/` com perfil e semente. A carga atual parece ser o perfil `large` (300.000 pedidos em `commerce`), e a semente não foi conferida aqui. Todos podem ser regenerados, e cada um tem validação independente em `validation/`.

| Schema | Tabelas | Linhas | Tamanho | Desafios | Equivalente real | Proposta |
|---|---|---|---|---|---|---|
| `commerce` | 6 | 1,46 M | 144 MB | 23 | nenhum adquirido | Manter. Modelagem relacional típica |
| `finance` | 4 | 0,41 M | 39 MB | 23 | nenhum adquirido | Manter |
| `logistics` | 5 | 0,08 M | 6,7 MB | 18 | BTS e FAF, parcialmente | Manter |
| `telemetry` | 4 | 1,24 M | 136 MB | 19 | nenhum adquirido | Manter até haver fonte real |
| `infra` | 6 | 0,35 M | 31 MB | 17 | nenhum adquirido | Manter até haver fonte real |
| `weather` | 2 | 1,26 M | 121 MB | 18 | GHCN, só 6 estações | Candidato a aposentar após ampliar o GHCN e reescrever os 18 desafios |
| `ocean` | 3 | 1,04 M | 94 MB | 17 | Argo e ICOADS | Candidato a aposentar após migrar os níveis do Argo e reescrever os 17 desafios |
| `benchmark` | 2 | 4,00 M | 346 MB | 15 | TLC, 41 M de linhas | Candidato a aposentar após adaptar os 15 desafios ao TLC |

## Fontes reais no PostgreSQL

Todas têm snapshot em `data/` com checksums e podem ser recriadas por `real_data`.

| Schema | Linhas | Tamanho | Desafios | Natureza | Proposta |
|---|---|---|---|---|---|
| `eia930` | 9,84 M | 1,32 GB | 4 | Série horária grande | Manter. Alternativa: Parquet e DuckDB, decisão sua |
| `ghcn_br` | 8,74 M | 1,08 GB | 10 | Todas as estações brasileiras do GHCN, 1991–2020 | Manter. Próximo passo: histórico completo |
| `comcat_full` | 2,15 M | 630 MB | 4 | Sismos de todas as magnitudes, 2010–2024 | Manter |
| `exoplanets` | 7 mil | 2,5 MB | 4 | Relacional | Manter |
| `argo` | 5,64 M | 1,08 GB | 4 | Catálogo de perfis e, desde 06/12/2026, `argo.levels` com 5.628.567 níveis validados contra os NetCDF | Manter. Os NetCDF seguem como fonte de verdade |
| `mrts_full` | 0,04 M | 4 MB | 4 | Todas as 64 categorias do MRTS, 1992 a agosto de 2026 | Manter |
| `nhtsa` | 0,26 M | 68 MB | 4 | Campanhas de recall desde 2010, com textos, e os produtos de cada uma | Manter |
| `m3` | 0,60 M | 53 MB | 4 | Todas as 87 categorias e 16 medidas do M3, 1992 a setembro de 2026 | Manter |
| `sec` | 0,07 M | 20 MB | 4 | Todos os fatos XBRL da Apple e da GE, 2009–2026 | Manter |
| `world_bank`, `bea`, `bls_cpi` | menos de 5 mil cada | menos de 1 MB cada | 4 cada | Pequenos e relacionais | Manter |

## Fontes reais fora do PostgreSQL

| Fonte | Formato | Tamanho em `data/` | Desafios | Acesso | Proposta |
|---|---|---|---|---|---|
| NYC TLC | 12 Parquet | 661 MB | 10 | DuckDB e, desde 06/12/2026, schema `tlc` no PostgreSQL (7,0 GB) e arquivo DuckDB (1,1 GB) | Manter as duas cópias |
| OPSD | Parquet | 125 MB | 4 | DuckDB | Manter em Parquet |
| BTS | 349 Parquet e ZIP | 12,1 GB | 4 | DuckDB, com cópia de 6,9 GB em `data/lab.duckdb` | Manter em Parquet. São 184 milhões de linhas |
| FAF | Parquet e ZIP | 21 MB | 4 | DuckDB | Manter em Parquet |
| CMS | Parquet e JSON | 2,8 MB | 4 | DuckDB | Manter em Parquet |
| RIS | Parquet | 3,1 MB | 4 | DuckDB | Manter em Parquet |
| SDSS | Parquet e FITS | 49 MB | 4 | DuckDB e `astropy` | Manter, FITS é nativo |
| Gaia | Parquet e VOTable | 11 MB | 4 | DuckDB | Manter em Parquet |
| ICOADS | NetCDF | 0,4 MB | 4 | `xarray` | Manter bruto |
| Argo, medições | NetCDF, 301 arquivos | 2,4 GB | 4 | `xarray` | Manter bruto |

## Infraestrutura

| Item | Estado |
|---|---|
| `lab` | Controle do projeto: `dataset`, `migrations` e `spatial_ref_sys` do PostGIS. **Não remover** |
| `public` | Vazio |
| Backup `sql_lab_backup.sql` | 1,0 GB, de 01/12/2026, não versionado. É anterior ao schema `tlc` e não foi restaurado em teste |
| Backup `data/backups/sql_lab_20261206.dump` | 1,10 GB, formato custom do `pg_dump`, com o schema `tlc`. SHA-256 `0b367d6d…bfe9e` em `.sha256` ao lado. Restaurado em banco descartável em 1 min 44 s, e as 72 tabelas tiveram contagens idênticas às do original. O banco de teste foi removido |
| Banco total | cerca de 9,5 GB com o `tlc`, contra a referência de 60 GB do projeto |

## Riscos antes de qualquer remoção

1. Remover um domínio sintético deixa seus desafios sem dados e quebra a aceitação em `tests/`. Cada aposentadoria exige migrar ou reescrever os desafios primeiro.
2. Os desafios sintéticos têm respostas verificáveis por construção. As fontes reais não têm, e a validação delas é por conferência com a origem.
3. Antes de apagar, gere um novo dump que inclua o `tlc` e teste a restauração em um banco descartável.
4. Preserve os volumes Docker em uso e o histórico Git, como pede o `AGENTS.md`.

## Ordem sugerida, um lote por vez

1. Novo backup com restauração testada.
2. Carregar os níveis do Argo e comparar todas as linhas com os NetCDF.
3. Ampliar o GHCN para mais estações e reescrever os desafios de `weather`.
4. Adaptar os desafios de `benchmark` ao TLC e decidir se o schema sai.
5. Reavaliar `ocean` com Argo e ICOADS.
