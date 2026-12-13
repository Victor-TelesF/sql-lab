# SQL Lab

Laboratório privado de investigação com SQL, bancos de dados e computação científica. O ambiente combina **PostgreSQL 17**, **DuckDB**, **Parquet** e formatos científicos nativos (**NetCDF**, **FITS**, **VOTable**, **MRT**, **XLSX**, **JSON**, **XML** e **CSV**) em **234 desafios** distribuídos entre oito domínios sintéticos e 21 recortes de dados reais. Há mais 36 exercícios na [trilha de matemática aplicada](challenges/applied_math/README.md). Há também 12 desafios de painéis na [trilha de Power BI](challenges/powerbi/README.md).

[Desafios sintéticos](challenges/README.md) · [Desafios com dados reais](challenges/real/README.md) · [Dicionário sintético](docs/data-dictionary.md) · [Catálogo de fontes reais](docs/datasets/README.md) · [Operação das fontes reais](docs/datasets/operations.md) · [Ponto de retomada](docs/proximas-etapas.md)

## Começar

Com o **Docker Compose v2** e os snapshots locais em `data/`, execute o comando na raiz do repositório.

```bash
docker compose up -d --build
```

O serviço `bootstrap` carrega os oito domínios sintéticos no perfil `large` com semente `2026` e publica os 12 recortes reais do PostgreSQL que estiverem faltando. Para aguardar o fim da carga, use `docker compose wait bootstrap`. [Operação e recuperação](docs/datasets/operations.md#abrir-o-laboratório-preparado)

Para usar a CLI sintética, basta ter Python 3.10+ no host e o Docker. O perfil padrão da CLI é `small`.

```bash
python3 lab.py up
python3 lab.py sql
```

Para conectar uma extensão ou cliente SQL (como no VS Code):
- **Servidor:** `localhost`
- **Porta:** `5502`
- **Banco:** `sql_lab`
- **Usuário:** `lab`
- **Senha:** `sql_lab_local_only`

Essas credenciais são exclusivas do laboratório local. Opcionalmente copie `.env.example` para `.env` antes da primeira execução para alterar porta, projeto Compose ou credenciais.

Salve suas tentativas em `workspace/desafios/<domínio>/<id>/`, por exemplo `workspace/desafios/commerce/c08/c08.sql`, e consultas soltas em `workspace/exploracao/`. Essas pastas são locais e ignoradas pelo Git (crie-as quando precisar). Soluções que você considerar boas vão para `solutions/<id>.sql`, que é versionada. Para executar um arquivo SQL no PostgreSQL:

```bash
python3 lab.py run workspace/desafios/commerce/c08/c08.sql
```

## Ambiente científico e dados reais

Com [uv](https://docs.astral.sh/uv/) e Python 3.13, sincronize o ambiente local para usar o JupyterLab e a CLI de dados reais.

```bash
uv sync --locked --extra argo --extra sdss --extra ris --extra bea
```

Para explorar os arquivos colunares, espectros, perfis oceânicos e notebooks em `workspace/`, inicie o JupyterLab:

```bash
.venv/bin/jupyter lab
```

Para desenhar séries, distribuições, funções, campos vetoriais e superfícies em scripts ou notebooks, use `ChartBuilder` e `ChartStyle` do pacote `sql_lab_tools.visualization`. [Guia e exemplos de visualização](docs/visualization.md)

Para baixar, preparar e validar localmente uma fonte real (armazenada em `data/`, ignorado pelo Git, ou no caminho definido em `SQL_LAB_DATA_ROOT`):

```bash
SNAPSHOT=$(uv run --no-sync python -m real_data comcat acquire)
uv run --offline --no-sync python -m real_data comcat prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data comcat validate
```

Consulte [Operação das fontes reais](docs/datasets/operations.md) para detalhes de manutenção e particularidades de aquisição offline (como `sec`, `mrts`, `m3`, `icoads`, `bls_cpi` e `nhtsa`).

### Fontes reais disponíveis (21 recortes · 84 desafios)

#### PostgreSQL

| Fonte (`real_data`) | Área | Recorte disponível | Dicionário |
|---|---|---|---|
| `comcat` · USGS ComCat | Sismologia | Sismos globais em janelas fechadas | [comcat.md](docs/datasets/comcat.md) |
| `argo` · Core Argo GDAC | Oceanografia | Metadados no PostgreSQL e perfis verticais em NetCDF | [argo.md](docs/datasets/argo.md) |
| `eia930` · EIA-930 | Energia elétrica | Balanço e intercâmbio horário das autoridades elétricas (2024) | [eia930.md](docs/datasets/eia930.md) |
| `sec` · SEC EDGAR/XBRL | Finanças corporativas | Fatos e relatórios anuais de Apple e General Electric (2022–2024) | [sec.md](docs/datasets/sec.md) |
| `ghcn` · GHCN-Daily v3 | Meteorologia | Precipitação e temperatura diária em 6 estações brasileiras (1991–2020) | [ghcn.md](docs/datasets/ghcn.md) |
| `bea` · BEA NIPA | Macroeconomia | Revisões do PIB real trimestral dos EUA (2023–2024, 24 divulgações) | [bea.md](docs/datasets/bea.md) |
| `exoplanets` · NASA Exoplanet Archive | Astronomia | 4.061 planetas confirmados de 3.403 hospedeiros (2015–2024, estudo local) | [exoplanets.md](docs/datasets/exoplanets.md) |
| `world_bank` · WDI | Economia e demografia | População, expectativa de vida e PIB per capita em 6 países latino-americanos (2000–2024) | [world-bank.md](docs/datasets/world-bank.md) |
| `mrts` · U.S. Census MRTS | Vendas no varejo | Estimativas mensais dos EUA por subsetor, com e sem ajuste sazonal (2018–2024) | [mrts.md](docs/datasets/mrts.md) |
| `bls_cpi` · BLS CPI-U | Preços ao consumidor | Índice geral mensal dos consumidores urbanos dos EUA, sem ajuste sazonal (2015–2024) | [bls-cpi.md](docs/datasets/bls-cpi.md) |
| `m3` · U.S. Census M3 | Indústria de transformação | Pedidos, embarques e estoques mensais dos EUA em oito categorias (2018–2025) | [m3.md](docs/datasets/m3.md) |
| `nhtsa` · NHTSA Recalls | Segurança veicular | Campanhas de recall recebidas nos EUA em 2024 | [nhtsa.md](docs/datasets/nhtsa.md) |

#### Parquet, DuckDB e formatos científicos

| Fonte (`real_data`) | Área | Recorte e formato | Dicionário |
|---|---|---|---|
| `tlc` · NYC TLC | Mobilidade urbana | Corridas de táxi e zonas em Parquet/DuckDB | [tlc.md](docs/datasets/tlc.md) |
| `sdss` · SDSS DR19 | Astronomia | Placa BOSS 015166 (1.000 registros em Parquet/DuckDB e 32 espectros FITS) | [sdss.md](docs/datasets/sdss.md) |
| `gaia` · Gaia DR3 | Astronomia | Cone de 1° nas Plêiades (27.536 fontes em Parquet/DuckDB e VOTable) | [gaia.md](docs/datasets/gaia.md) |
| `ris` · RIPE RIS | Redes | 5 min do coletor RRC15 em São Paulo (232.087 eventos em MRT e Parquet/DuckDB) | [ris.md](docs/datasets/ris.md) |
| `bts` · BTS Airline On-Time | Aviação | Partidas de Chicago O’Hare e Midway em jan/jul 2024 (Parquet/DuckDB) | [bts.md](docs/datasets/bts.md) |
| `cms` · CMS Open Payments | Saúde | Pagamentos gerais em Vermont em 2024 (Parquet/DuckDB) | [cms.md](docs/datasets/cms.md) |
| `faf` · Freight Analysis Framework | Logística de cargas | FAF6.0 regional de 2022 na região de Detroit (Parquet/DuckDB) | [faf.md](docs/datasets/faf.md) |
| `opsd` · Open Power System Data | Energia elétrica | Séries horárias de carga, solar, eólica e preço em 2019 (Parquet/DuckDB, estudo local) | [opsd.md](docs/datasets/opsd.md) |
| `icoads` · ICOADS R3.0.0 | Oceanografia | Temperatura mensal do mar e número de observações em 121 células do Atlântico Sul (2005–2014, NetCDF) | [icoads.md](docs/datasets/icoads.md) |

O [catálogo de fontes reais](docs/datasets/README.md) lista todas as 36 fontes mapeadas para o laboratório, incluindo o piloto do [ALFRED](docs/datasets/alfred-piloto.md) e as fontes ainda apenas catalogadas. Os enunciados ficam em [desafios com dados reais](challenges/real/README.md).

## Domínios sintéticos e uso cotidiano

```bash
python3 lab.py status
python3 lab.py validate
python3 lab.py down
```

`down` preserva os volumes de dados. `up` com a mesma escala e semente mantém os dados existentes; para mudar escala ou semente, use `seed --replace`. `validate` verifica a integridade e os cenários de estudo.

Para trabalhar com um único domínio, passe `--domain` (`commerce`, `telemetry`, `finance`, `weather`, `ocean`, `logistics`, `infra` ou `benchmark`) em `up`, `migrate`, `seed`, `validate` e `status`:

```bash
python3 lab.py up --domain commerce
python3 lab.py status --domain commerce
python3 lab.py up --domain finance --scale medium
python3 lab.py validate --domain finance
```

| Escala | Clientes | Pedidos | Posições de telemetria antes das falhas | Carteiras | Contratos financeiros | Estações meteorológicas | Transectos oceânicos | Redes logísticas | Hosts de infraestrutura | Eventos de benchmark |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `small` | 300 | 1.200 | 9.600 | 12 | 240 | 4 | 1 | 1 | 2 | 20.000 |
| `medium` | 3.000 | 30.000 | 120.000 | 100 | 4.000 | 16 | 6 | 16 | 16 | 500.000 |
| `large` | 12.000 | 300.000 | 1.200.000 | 1.000 | 40.000 | 96 | 40 | 128 | 128 | 4.000.000 |

`small` é o perfil padrão. Escolha `medium` ou `large` por domínio quando a investigação exigir mais volume ou teste de desempenho. A referência de armazenamento para persistência de bancos, arquivos de estudo e índices é de aproximadamente 60 GB. [Medição dos perfis sintéticos](docs/verification.md#lote-10--aceitação-do-conjunto-completo) · [Inventário da seleção inicial da Fase 2](docs/datasets/phase-two-closeout.md)

Para substituir explicitamente os dados de um domínio (por exemplo, ao adotar `commerce` v3 ou `telemetry` v3 sobre uma carga anterior):

```bash
python3 lab.py seed --domain commerce --scale medium --seed 2027 --replace
python3 lab.py validate --domain commerce
```

`--replace` trunca e repopula apenas os domínios selecionados em uma única transação, preservando os índices de estudo e revertendo a operação em caso de falha.

| Domínio (`--domain`) | Desafios | Foco do cenário | Referências |
|---|---:|---|---|
| `commerce` (v3) | 23 | Clientes, pedidos, pagamentos, estornos, entregas e sazonalidade | [Dicionário](docs/data-dictionary.md#comércio) · [Desafios](challenges/README.md#comércio) |
| `telemetry` (v3) | 19 | Sensores, lotes de ingestão, retransmissões, conflitos e reprocessamento | [Dicionário](docs/data-dictionary.md#telemetria) · [Desafios](challenges/README.md#telemetria) · [Operação](docs/maintenance.md#aceitação-dos-desafios-de-telemetria-v3) |
| `finance` | 23 | Fluxo de caixa, juros, desconto, indexação e inflação | [Dicionário](docs/data-dictionary.md#finanças-e-economia) · [Desafios](challenges/README.md#finanças-e-economia) |
| `weather` | 18 | Séries de temperatura, umidade, chuva e qualidade (2023–2025) | [Dicionário](docs/data-dictionary.md#meteorologia) · [Desafios](challenges/README.md#meteorologia) |
| `ocean` | 17 | Campanha de 4 dias com maré, propagação em transectos e correntes | [Dicionário](docs/data-dictionary.md#oceanografia) · [Desafios](challenges/README.md#oceanografia) |
| `logistics` | 18 | Rotas, filas de transferência, prazos e capacidade de transporte | [Dicionário](docs/data-dictionary.md#logística-e-operações) · [Desafios](challenges/README.md#logística-e-operações) |
| `infra` | 17 | Reservas, demanda, latência e disponibilidade em janela semanal | [Dicionário](docs/data-dictionary.md#infraestrutura-computacional) · [Desafios](challenges/README.md#infraestrutura-computacional) |
| `benchmark` | 15 | Seletividade, planos de execução e custo de índices | [Dicionário](docs/data-dictionary.md#benchmark-e-otimização) · [Desafios](challenges/README.md#benchmark-e-otimização) · [Protocolo](docs/benchmark.md) |

## Validação e estrutura do repositório

Testes unitários dos geradores sintéticos e suíte integrada offline (PostgreSQL sintético + conferência dos 21 recortes reais em ambiente sem rede externa no Linux/WSL):

```bash
python3 -m unittest tests/test_seed.py
unshare -Urn .venv/bin/python tests/real_data_acceptance.py
```

Organização principal:
- `lab.py`, `compose.yaml`, `migrations/`, `domains/`, `seeds/`: CLI, banco PostgreSQL, schemas e geradores dos domínios sintéticos.
- `real_data/`: módulos de aquisição, preparação, publicação e validação dos 21 recortes reais.
- `challenges/`: 150 desafios sintéticos e 84 desafios com dados reais.
- `docs/`: dicionários, catálogo, operação, manutenção e registros de aceitação.
- `tests/` e `validation/`: checagens de integridade SQL, testes unitários e suítes de aceitação.
- `workspace/desafios/` e `workspace/exploracao/`: suas tentativas e consultas soltas, ignoradas pelo Git. Scripts de carga e checagem por fonte ficam em `workspace/<fonte>/`.
- `solutions/`: soluções de referência versionadas. `data/`: dados locais ignorados pelo Git.
