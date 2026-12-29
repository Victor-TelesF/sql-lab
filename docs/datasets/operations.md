# Operação das fontes reais

## Abrir o laboratório preparado

```bash
docker compose up -d --build
```

O serviço `bootstrap` aguarda o PostgreSQL, aplica as migrations e preenche os domínios sintéticos ausentes com o perfil `large` e a semente `2026`. Em seguida publica os recortes reais escolhidos em `SQL_LAB_REAL_DATA` (`basic`, `full`, `none` ou uma lista de fontes) que ainda faltam no banco. Para cada fonte, usa o snapshot fixado em [bootstrap.py](../../bootstrap.py) quando ele está em `data/`; sem ele, baixa a fonte da origem oficial com os parâmetros documentados e publica o snapshot obtido, avisando no log quando o identificador difere do fixado. `sec`, `bls_cpi`, `nhtsa` e `m3` dependem de arquivos baixados à mão e são puladas com aviso quando eles faltam. No `full`, o TLC também é copiado para o schema `tlc` do PostgreSQL. As cargas já publicadas conservam o perfil, a semente, o snapshot e os dados. O recorte automático da EIA-930 cobre os dois semestres de 2024.

`docker compose wait bootstrap` aguarda a conclusão da carga. Use `docker compose logs bootstrap` para consultar o progresso. O log termina com um resumo por fonte: carregada, preservada, pulada ou com falha. Uma falha numa fonte real não interrompe as demais, mas o serviço sai com erro; depois de corrigir a causa, rode `docker compose up bootstrap`. As fontes já carregadas permanecem no volume. O serviço lê e grava os snapshots em `data/` ou no caminho de `SQL_LAB_DATA_ROOT` e o primeiro build baixa a imagem base e as dependências. DuckDB, Parquet e os formatos científicos usados fora do banco continuam acessíveis pelos arquivos locais. Ao final, se alguma fonte mudou, o `bootstrap` regenera `data/lab.duckdb` com as fontes publicadas só em Parquet, para clientes como o DataGrip ([guia](../datagrip.md)); uma falha nesse passo aparece no resumo como `lab.duckdb`.

O PostgreSQL usa `localhost:5502`, banco `sql_lab` e as credenciais locais do README. Neste checkout, o `.env` seleciona o projeto `sql-lab-study`. O volume anterior, `sql-lab-investigative_lab_data`, guarda a versão legada. Para subir somente o banco e escolher o perfil e os domínios sintéticos, use `python3 lab.py up --help`. Para abrir o `psql`, use `python3 lab.py sql`.

Para abrir o ambiente científico, execute `.venv/bin/jupyter lab` na raiz e salve notebooks de estudo em [investigation/](../../investigation/). Cada recorte tem comandos de acesso no dicionário. [ComCat](comcat.md) · [NYC TLC](tlc.md) · [Argo](argo.md) · [EIA-930](eia930.md) · [SDSS DR19](sdss.md) · [Gaia DR3](gaia.md) · [SEC EDGAR/XBRL](sec.md) · [RIPE RIS](ris.md) · [GHCN-Daily](ghcn.md) · [BTS Airline On-Time](bts.md) · [CMS Open Payments](cms.md) · [FAF6](faf.md) · [OPSD](opsd.md) · [BEA](bea.md) · [NASA Exoplanet Archive](exoplanets.md) · [World Development Indicators](world-bank.md) · [MRTS](mrts.md) · [M3](m3.md) · [ICOADS](icoads.md) · [CPI-U](bls-cpi.md) · [NHTSA](nhtsa.md) · [Desafios](../../challenges/real/README.md)

## Preparar ou atualizar um recorte

A manutenção de uma instalação nova usa Python 3.13 e `uv sync --locked --extra argo --extra sdss --extra ris --extra bea`. O ambiente comum declara NumPy, SciPy, pandas, Polars, DuckDB, Statsmodels, Matplotlib, JupyterLab e psycopg. O extra Argo instala netCDF4 e Xarray. O extra SDSS instala Astropy para os FITS. O extra RIS instala o leitor de arquivos MRT. O extra BEA instala o leitor das planilhas XLSX do BEA e do MRTS, usado também na conferência do M3.

```bash
SNAPSHOT=$(uv run --no-sync python -m real_data comcat_full acquire | tail -1)
uv run --offline --no-sync python -m real_data comcat_full prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data comcat_full validate
```

Use a mesma sequência com `tlc`, `argo`, `eia930`, `sdss`, `gaia`, `ris`, `ghcn_br`, `bts`, `cms`, `faf`, `opsd`, `bea`, `exoplanets` ou `world_bank` para mantê-los independentemente. `acquire --help` apresenta o recorte e os seletores disponíveis. `acquire` consulta a fonte e escreve um snapshot de entrada com URLs, data, parâmetros, tamanhos e SHA-256. A preparação e validação usam a cópia local. Para repetir uma carga existente, passe o mesmo identificador de snapshot.

Para o BTS, `acquire` baixa 349 ZIPs, 8,4 GB, e confere cada um com `real_data/bts_archives.csv`. A preparação leva cerca de 3 minutos e usa até 2 GB temporários. [Dicionário do BTS](bts.md)

Para a SEC, `acquire` importa os quatro JSON já baixados para a inbox local. Os comandos e a organização das pastas estão no [dicionário SEC](sec.md#acesso-e-reprodução).

Para o MRTS, use `mrts_full`. O `acquire` baixa o XLSX da revisão de 2026 e verifica o checksum. Conserve `data/mrts/`: o ZIP de 17/11/2026 guardado ali é a referência do teste. [Comandos e dicionário do MRTS](mrts.md#acesso-e-reprodução)

Para o M3, `acquire --from-directory PASTA` importa o ZIP de 03/11/2026 e os três XLSX históricos com os hashes da edição avaliada. A carga lê o ZIP e a conferência independente lê os XLSX. [Comandos e dicionário do M3](m3.md#acesso-e-reprodução)

Para o ICOADS, importe os seis arquivos do piloto com `acquire --from-directory PASTA`. A preparação publica os dois NetCDF nativos para leitura direta. [Instalação e leitura das unidades](icoads.md)

Para o CPI-U, `acquire --from-directory PASTA` importa o JSON da API e o CSV extraído do suplemento de dezembro de 2024. [Dicionário do CPI-U](bls-cpi.md)

Para a NHTSA, `acquire --from-directory PASTA` importa a exportação do DOT, seus metadados e o ZIP com leiaute da NHTSA. A carga lê o ZIP. A aceitação confere as campanhas de 2024 com a exportação do DOT. [Dicionário da NHTSA](nhtsa.md#acesso-e-reprodução)

As cargas PostgreSQL são verificadas e publicadas em transação. NYC TLC, SDSS, Gaia, RIPE RIS, BTS, CMS, FAF e OPSD publicam um ponteiro local após validar os arquivos usados pelas views DuckDB. Dados anteriores ficam disponíveis para recuperação com seu identificador. `SQL_LAB_DATA_ROOT` muda o diretório de snapshots para um local com espaço suficiente. Por padrão os arquivos ficam em `data/`, ignorado pelo Git. Conserve os arquivos referenciados pelas cargas ativas.

## Trocar uma carga antiga pela completa

O `bootstrap` não substitui uma carga já publicada, mesmo quando o repositório passa a fixar um snapshot maior. Para trocar o M3 e a SEC pequenos pelos completos, crie o snapshot com `acquire`, como nos dicionários, e publique-o. Os identificadores estão em [bootstrap.py](../../bootstrap.py).

```bash
docker compose run --rm -e PGOPTIONS= bootstrap /lab/.venv/bin/python -m real_data m3 prepare 1c602890e217fcac4af06c8862f9f92e62600c43b67e3ccd00431c0ec83e3abd
```

```bash
docker compose run --rm -e PGOPTIONS= bootstrap /lab/.venv/bin/python -m real_data sec prepare 2166fec372945777ceddea3b4892e89e834b4cc7b8bef019e8db6e40d8e1147a
```

O `PGOPTIONS` vazio desliga a preservação só nesse comando. Sem ele, o `prepare` dentro do contêiner termina sem trocar nada.

## Atualizar o modelo relacional de uma carga existente

Para Logística, rode `python3 lab.py migrate --domain logistics` e então `python3 lab.py validate --domain logistics`. A transação compara os eventos reconstruídos com os dados existentes e mantém o perfil e a semente.

Para EIA-930, Exoplanetas, BEA e Argo, consulte o `snapshot_id` na relação `dataset` da fonte e passe esse identificador a `prepare`. A conversão usa os arquivos locais e preserva o instante de publicação. Os dicionários indicam os novos vínculos usados nas consultas. Views de estudo que dependam das colunas removidas podem bloquear a mudança. Nesse caso, adapte a definição ao novo modelo antes de repetir `prepare`.

## Verificar as fontes instaladas

A validação integrada confere o PostgreSQL sintético, os checksums, os dados reais publicados, a cobertura necessária para os desafios e os caminhos de falha em ambientes descartáveis. No WSL/Linux, a execução pode usar um namespace de rede sem interfaces externas. O PostgreSQL é acessado pelo socket local do Docker.

```bash
unshare -Urn .venv/bin/python tests/real_data_acceptance.py
```

Os registros de aceitação reúnem recortes, volumes, versões, testes e limitações. [Primeira rodada](first-round.md) · [EIA-930](eia930-acceptance.md) · [SDSS DR19](sdss-acceptance.md) · [Gaia DR3](gaia-acceptance.md) · [SEC EDGAR/XBRL](sec-acceptance.md) · [RIPE RIS](ris-acceptance.md) · [GHCN-Daily](ghcn-acceptance.md) · [BTS Airline On-Time](bts-acceptance.md) · [CMS Open Payments](cms-acceptance.md) · [FAF6](faf-acceptance.md) · [OPSD](opsd-acceptance.md) · [BEA](bea-acceptance.md) · [NASA Exoplanet Archive](exoplanets-acceptance.md) · [World Development Indicators](world-bank-acceptance.md) · [MRTS](mrts-acceptance.md) · [M3](m3-acceptance.md) · [ICOADS](icoads-acceptance.md) · [CPI-U](bls-cpi-acceptance.md) · [NHTSA](nhtsa-acceptance.md)
