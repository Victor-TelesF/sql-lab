# DataGrip

O DataGrip no Windows abre dois bancos do laboratório: o PostgreSQL de estudo e um arquivo DuckDB com as fontes que existem só em Parquet.

## PostgreSQL

Crie uma conexão PostgreSQL com os valores da seção [Conectar](../README.md#conectar) do README.

## Fontes em Parquet: `data/lab.duckdb`

BTS, CMS, FAF, Gaia, OPSD, RIS e SDSS ficam em Parquet, em pastas nomeadas pelo snapshot. O arquivo `data/lab.duckdb` copia o Parquet atual de cada uma para uma tabela, com os nomes usados nos dicionários:

| Tabela | Fonte |
|---|---|
| `bts_flights` | [BTS Airline On-Time](datasets/bts.md) |
| `cms_general_payments` | [CMS Open Payments](datasets/cms.md) |
| `faf_flows` | [FAF6](datasets/faf.md) |
| `gaia_sources` | [Gaia DR3](datasets/gaia.md) |
| `opsd_hourly` | [OPSD](datasets/opsd.md) |
| `ris_updates` | [RIPE RIS](datasets/ris.md) |
| `sdss_catalog` | [SDSS DR19](datasets/sdss.md) |

A tabela `lab_catalog` registra, para cada tabela, a fonte, o snapshot, o checksum do Parquet copiado (no BTS, o da lista de checksums dos arquivos mensais), as linhas e o instante da geração. As fontes sem snapshot publicado ficam de fora. O arquivo não tem caminhos para o Linux, por isso abre igual no Windows e no WSL. Ele é gravado no formato de armazenamento do DuckDB 1.1, que drivers mais antigos também leem.

O arquivo tem 6,9 GB, quase tudo de `bts_flights`, com 184 milhões de voos. Pelo `\\wsl.localhost`, consultas que varrem muitos anos do BTS podem demorar: filtre por `flight_date` e escolha só as colunas necessárias, ou use o DuckDB dentro do WSL.

O `bootstrap` confere o arquivo a cada subida e só o regenera quando alguma fonte mudou. Para regenerar à mão, por exemplo depois de preparar um snapshot novo:

```bash
.venv/bin/python -m real_data catalog
```

O arquivo é uma cópia de estudo. A fonte de verdade continua sendo o Parquet validado de cada recorte.

### Conexão no DataGrip

1. **Data Source → DuckDB**. Deixe o DataGrip baixar o driver.
2. Em **File**, informe `\\wsl.localhost\Ubuntu\<caminho do clone>\data\lab.duckdb`. Dentro do WSL, `wslpath -w data/lab.duckdb` mostra o caminho.
3. Em **Advanced**, acrescente a propriedade `duckdb.read_only` com o valor `true`. Assim a cópia não é alterada por engano e o `bootstrap` pode regenerá-la com a conexão aberta.
4. Em **Options → Startup script**, use `SET TimeZone = 'UTC';`. O `utc_hour` do OPSD é `TIMESTAMPTZ` e, sem isso, aparece no fuso do Windows.

Depois de regenerar o arquivo, use **Refresh** na conexão.

As consultas nessa conexão usam a sintaxe do DuckDB, não a do PostgreSQL.

### TLC

As corridas do TLC estão no schema `tlc` do PostgreSQL e também numa cópia DuckDB em `data/tlc/duckdb/`. Com 1,1 GB, essa cópia fica lenta quando lida do Windows pelo `\\wsl.localhost`. Para o TLC, prefira a conexão PostgreSQL ou o DuckDB dentro do WSL.
