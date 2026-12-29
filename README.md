# SQL Lab

Um laboratório para praticar SQL, análise de dados e painéis com dados de verdade. Ele sobe um **PostgreSQL 17** no Docker já preenchido com oito domínios sintéticos e recortes de fontes públicas, como terremotos do USGS, energia elétrica dos EUA, chuva no Brasil e 41 milhões de corridas de táxi de Nova York. Para os arquivos fora do banco, o laboratório usa **DuckDB**, **Parquet** e formatos científicos como **NetCDF** e **FITS**.

São **234 desafios** de SQL, mais 36 exercícios de [matemática aplicada](challenges/applied_math/README.md) e 12 de [Power BI](challenges/powerbi/README.md). Os enunciados trazem a pergunta e as regras, e as técnicas ficam por sua conta.

[Desafios sintéticos](challenges/README.md) · [Desafios com dados reais](challenges/real/README.md) · [Power BI](challenges/powerbi/README.md) · [Dicionário de dados pesquisável](https://sql-lab-dicionario.vercel.app) ([fonte](docs/dicionario-consolidado.md)) · [Dicionário sintético](docs/data-dictionary.md) · [Catálogo de fontes reais](docs/datasets/README.md)

## Começar

Você precisa de **Git** e **Docker** com Compose v2. No Windows, use o Docker Desktop ou o Docker dentro do WSL2. A carga padrão ocupa cerca de 3 GB.

```bash
git clone https://github.com/Victor-TelesF/sql-lab.git
cd sql-lab
cp .env.example .env
docker compose up -d --build
```

O `docker compose up` sobe o banco e roda o serviço `bootstrap`, que prepara os dados sozinho:

1. cria os schemas e gera os oito domínios sintéticos no perfil `large`, com semente `2026`;
2. baixa das origens oficiais as fontes reais escolhidas e as publica no PostgreSQL;
3. confere a integridade e mostra um resumo do que foi carregado, preservado, pulado ou que falhou.

Acompanhe a carga e espere o fim com:

```bash
docker compose logs -f bootstrap
docker compose wait bootstrap
```

Num teste com clone novo, a primeira carga levou cerca de 8 minutos na opção padrão, incluindo o build das imagens; o tempo varia com a máquina e a conexão. As fontes já carregadas ficam no volume do banco: subir de novo é rápido e não baixa nada outra vez.

### Escolher os dados reais

Defina `SQL_LAB_REAL_DATA` no `.env` antes do `docker compose up`:

| Valor | O que entra no banco | Espaço aproximado |
|---|---|---|
| `basic` (padrão) | ComCat, EIA-930, BEA, exoplanetas, Banco Mundial e MRTS | 4 GB |
| `full` | `basic` mais GHCN Brasil (3.219 estações), Core Argo e as 41 milhões de corridas do TLC | 18 GB |
| `none` | só os domínios sintéticos | 1 GB |
| lista | as fontes que você escrever, separadas por vírgula, por exemplo `comcat_full,world_bank,tlc` | varia |

Quatro fontes exigem arquivos baixados à mão e são puladas com aviso quando eles faltam: `sec` ([como obter](docs/datasets/sec.md)), `bls_cpi` ([como obter](docs/datasets/bls-cpi.md)), `nhtsa` ([como obter](docs/datasets/nhtsa.md)) e `m3` ([como obter](docs/datasets/m3.md)). O M3 aceita só a edição avaliada, que o Census já substituiu. Coloque os arquivos onde o dicionário indica e rode `docker compose up bootstrap` de novo.

As origens publicam revisões. Quando o download devolve uma versão diferente da documentada, o log avisa, e algumas contagens dos dicionários e enunciados podem não bater exatamente.

## Conectar

| Campo | Valor |
|---|---|
| Servidor | `localhost` |
| Porta | `5502` |
| Banco | `sql_lab` |
| Usuário | `lab` |
| Senha | `sql_lab_local_only` |

São os valores do `.env.example`, que você pode trocar antes da primeira subida. O banco só aceita conexões da própria máquina. Funciona com DBeaver, a extensão PostgreSQL do VS Code, `psql` ou qualquer cliente SQL. Para abrir um `psql` sem instalar nada:

```bash
docker compose exec postgres psql -U lab -d sql_lab
```

Para o Power BI, siga o [guia de conexão](docs/powerbi.md). Para consultar no DataGrip as fontes que existem só em Parquet, use o arquivo DuckDB descrito no [guia do DataGrip](docs/datagrip.md).

## Por onde começar

- **SQL desde o início:** os desafios de [comércio](challenges/README.md#comércio), na ordem C01, C02, C03…
- **Dados reais:** o [catálogo de desafios reais](challenges/real/README.md), um bloco por fonte, cada um com o seu dicionário.
- **Painéis:** a [trilha de Power BI](challenges/powerbi/README.md), do PB01 ao PB12.

Guarde suas tentativas em `workspace/desafios/<domínio>/<id>/`, por exemplo `workspace/desafios/commerce/c08/c08.sql`, e consultas soltas em `workspace/exploracao/`. Essas pastas ficam fora do Git. Para executar um arquivo SQL:

```bash
python3 lab.py run workspace/desafios/commerce/c08/c08.sql
```

## Comandos do dia a dia

```bash
python3 lab.py status      # o que está carregado
python3 lab.py validate    # integridade dos domínios sintéticos
python3 lab.py sql         # abre o psql
docker compose down        # desliga e preserva os dados
```

`docker compose down -v` apaga o volume do banco; a próxima subida carrega tudo de novo. Para trabalhar com outro perfil ou domínio sintético, veja `python3 lab.py up --help` e a seção [Domínios sintéticos](#domínios-sintéticos).

### Problemas comuns

- **Porta 5502 ocupada:** troque `POSTGRES_PORT` no `.env`.
- **Uma fonte real falhou:** o resumo no fim do log mostra qual. Normalmente é rede ou uma origem fora do ar; rode `docker compose up bootstrap` para tentar de novo. As fontes já carregadas são preservadas.
- **Recomeçar do zero:** `docker compose down -v` apaga o banco. Os downloads ficam em `data/`; apague a pasta para baixar tudo de novo. No Linux, se o sistema recusar porque os arquivos foram gravados pelo contêiner, use `sudo rm -rf data`.

## Ambiente Python e arquivos fora do banco

Para os notebooks, a CLI das fontes reais e as fontes em Parquet, DuckDB e formatos científicos, instale o [uv](https://docs.astral.sh/uv/) e sincronize o ambiente com Python 3.13:

```bash
uv sync --locked --extra argo --extra sdss --extra ris --extra bea
.venv/bin/jupyter lab
```

Para baixar, preparar e validar uma fonte real pela linha de comando, por exemplo uma que fica fora do PostgreSQL:

```bash
SNAPSHOT=$(uv run --no-sync python -m real_data gaia acquire)
uv run --offline --no-sync python -m real_data gaia prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data gaia validate
```

Os dados ficam em `data/`, fora do Git, ou no caminho de `SQL_LAB_DATA_ROOT`. Para desenhar séries, distribuições e superfícies, use `sql_lab_tools.visualization`. [Operação das fontes reais](docs/datasets/operations.md) · [Guia de visualização](docs/visualization.md)

## Fontes reais

O repositório não traz dados: cada fonte é baixada da origem oficial na sua máquina. O dicionário de cada uma registra a procedência, a licença ou os termos de uso e a forma de citar. Ao publicar algo feito com esses dados, cite a fonte original.

### No PostgreSQL

| Fonte | Área | Recorte | Carga | Dicionário |
|---|---|---|---|---|
| `comcat_full` · USGS ComCat | Sismologia | 2,1 milhões de sismos de todas as magnitudes no mundo (2010–2024) | `basic` | [comcat.md](docs/datasets/comcat.md) |
| `eia930` · EIA-930 | Energia elétrica | Balanço, geração e intercâmbio horário das autoridades elétricas dos EUA (2024) | `basic` | [eia930.md](docs/datasets/eia930.md) |
| `bea` · BEA NIPA | Macroeconomia | Revisões do PIB real trimestral dos EUA (2023–2024, 24 divulgações) | `basic` | [bea.md](docs/datasets/bea.md) |
| `exoplanets` · NASA Exoplanet Archive | Astronomia | 4.061 planetas confirmados de 3.403 estrelas (2015–2024) | `basic` | [exoplanets.md](docs/datasets/exoplanets.md) |
| `world_bank` · WDI | Economia e demografia | População, expectativa de vida e PIB por habitante em 6 países latino-americanos (2000–2024) | `basic` | [world-bank.md](docs/datasets/world-bank.md) |
| `mrts_full` · Census MRTS | Varejo | Vendas mensais dos EUA em 64 categorias, com e sem ajuste sazonal (1992 a agosto de 2026) | `basic` | [mrts.md](docs/datasets/mrts.md) |
| `m3` · Census M3 | Indústria | Pedidos, embarques e estoques mensais dos EUA em 87 categorias (1992 a setembro de 2026) | manual | [m3.md](docs/datasets/m3.md) |
| `sec` · SEC EDGAR/XBRL | Finanças corporativas | 66.503 fatos dos relatórios de Apple e General Electric (2009–2026) | manual | [sec.md](docs/datasets/sec.md) |
| `bls_cpi` · BLS CPI-U | Preços | Índice de preços ao consumidor dos EUA (2015–2024) | manual | [bls-cpi.md](docs/datasets/bls-cpi.md) |
| `nhtsa` · NHTSA Recalls | Segurança veicular | 15.435 campanhas de recall nos EUA desde 2010, com os textos do defeito e os produtos afetados | manual | [nhtsa.md](docs/datasets/nhtsa.md) |
| `ghcn_br` · GHCN-Daily Brasil | Meteorologia | Chuva e temperatura diária em 3.219 estações brasileiras, 8,7 milhões de linhas (1991–2020) | `full` | [ghcn.md](docs/datasets/ghcn.md) |
| `argo` · Core Argo | Oceanografia | Perfis verticais do Atlântico Sul em 2024 | `full` | [argo.md](docs/datasets/argo.md) |
| `tlc` · NYC TLC | Mobilidade urbana | 41 milhões de corridas de táxi amarelo em 2024 | `full` | [tlc.md](docs/datasets/tlc.md) |

### Em Parquet, DuckDB e formatos científicos

Estas fontes não entram no banco. Baixe e prepare cada uma pela CLI `real_data` mostrada acima.

| Fonte | Área | Recorte e formato | Dicionário |
|---|---|---|---|
| `sdss` · SDSS DR19 | Astronomia | Placa BOSS 015166: 1.000 registros em Parquet e 32 espectros FITS | [sdss.md](docs/datasets/sdss.md) |
| `gaia` · Gaia DR3 | Astronomia | Cone de 1° nas Plêiades: 27.536 fontes em Parquet e VOTable | [gaia.md](docs/datasets/gaia.md) |
| `ris` · RIPE RIS | Redes | 5 minutos do coletor RRC15 em São Paulo, em MRT e Parquet | [ris.md](docs/datasets/ris.md) |
| `bts` · BTS On-Time | Aviação | 184 milhões de voos domésticos dos EUA (1987–1989 e 2000 a outubro de 2026). Baixa 8,4 GB | [bts.md](docs/datasets/bts.md) |
| `cms` · CMS Open Payments | Saúde | Pagamentos gerais em Vermont em 2024 | [cms.md](docs/datasets/cms.md) |
| `faf` · Freight Analysis Framework | Cargas | Fluxos de 2022 na região de Detroit | [faf.md](docs/datasets/faf.md) |
| `opsd` · Open Power System Data | Energia elétrica | Carga, solar, eólica e preço horários em 2019 | [opsd.md](docs/datasets/opsd.md) |
| `icoads` · ICOADS | Oceanografia | Temperatura mensal do mar no Atlântico Sul (2005–2014, NetCDF) | [icoads.md](docs/datasets/icoads.md) |

O [catálogo de fontes](docs/datasets/README.md) lista também as fontes avaliadas e ainda não instaladas.

## Domínios sintéticos

Os oito domínios são gerados por código, de forma reproduzível pela semente, e contêm armadilhas planejadas para os desafios. O `bootstrap` usa o perfil `large`; a CLI permite outros perfis por domínio.

| Domínio | Desafios | Cenário | Referências |
|---|---:|---|---|
| `commerce` | 23 | Clientes, pedidos, pagamentos, estornos, entregas e sazonalidade | [Dicionário](docs/data-dictionary.md#comércio) · [Desafios](challenges/README.md#comércio) |
| `telemetry` | 19 | Sensores, lotes de ingestão, retransmissões, conflitos e reprocessamento | [Dicionário](docs/data-dictionary.md#telemetria) · [Desafios](challenges/README.md#telemetria) |
| `finance` | 23 | Fluxo de caixa, juros, desconto, indexação e inflação | [Dicionário](docs/data-dictionary.md#finanças-e-economia) · [Desafios](challenges/README.md#finanças-e-economia) |
| `weather` | 18 | Temperatura, umidade, chuva e qualidade (2023–2025) | [Dicionário](docs/data-dictionary.md#meteorologia) · [Desafios](challenges/README.md#meteorologia) |
| `ocean` | 17 | Maré, propagação em transectos e correntes | [Dicionário](docs/data-dictionary.md#oceanografia) · [Desafios](challenges/README.md#oceanografia) |
| `logistics` | 18 | Rotas, filas de transferência, prazos e capacidade | [Dicionário](docs/data-dictionary.md#logística-e-operações) · [Desafios](challenges/README.md#logística-e-operações) |
| `infra` | 17 | Reservas, demanda, latência e disponibilidade | [Dicionário](docs/data-dictionary.md#infraestrutura-computacional) · [Desafios](challenges/README.md#infraestrutura-computacional) |
| `benchmark` | 15 | Seletividade, planos de execução e custo de índices | [Dicionário](docs/data-dictionary.md#benchmark-e-otimização) · [Desafios](challenges/README.md#benchmark-e-otimização) · [Protocolo](docs/benchmark.md) |

| Perfil | Clientes | Pedidos | Posições de telemetria | Contratos | Estações | Eventos de benchmark |
|---|---:|---:|---:|---:|---:|---:|
| `small` | 300 | 1.200 | 9.600 | 240 | 4 | 20.000 |
| `medium` | 3.000 | 30.000 | 120.000 | 4.000 | 16 | 500.000 |
| `large` | 12.000 | 300.000 | 1.200.000 | 40.000 | 96 | 4.000.000 |

Para trocar o perfil ou a semente de um domínio, substituindo os dados numa única transação:

```bash
python3 lab.py seed --domain commerce --scale medium --seed 2027 --replace
python3 lab.py validate --domain commerce
```

## Estrutura do repositório

- `compose.yaml`, `bootstrap.py`, `lab.py`: banco, carga automática e CLI.
- `domains/`, `seeds/`, `migrations/`: schemas e geradores dos domínios sintéticos.
- `real_data/`: aquisição, preparação, publicação e validação das fontes reais.
- `challenges/`: enunciados por domínio, fonte e trilha.
- `docs/`: dicionários, catálogo de fontes, operação e registros de aceitação.
- `validation/` e `tests/`: conferências em SQL, testes unitários e suítes de aceitação.
- `workspace/`: suas tentativas, fora do Git, e scripts auxiliares por fonte.

Os testes rodam com:

```bash
python3 -m unittest tests/test_seed.py
unshare -Urn .venv/bin/python tests/real_data_acceptance.py
```

O histórico de lotes, validações e pendências está em [Próximas etapas](docs/proximas-etapas.md).

## Licença

O código, os enunciados e a documentação estão sob a [licença MIT](LICENSE). Os dados das fontes reais não fazem parte do repositório e seguem os termos de cada origem, registrados no dicionário correspondente.
