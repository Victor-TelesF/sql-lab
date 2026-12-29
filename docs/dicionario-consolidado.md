# Dicionário de dados consolidado

Todas as tabelas do laboratório em um só lugar, com uma linha por coluna. Para pesquisar, use o [site do dicionário](https://sql-lab-dicionario.vercel.app), gerado a partir deste arquivo.

As regras de negócio dos domínios sintéticos ficam no [dicionário sintético](data-dictionary.md). A procedência, a licença e os limites das fontes reais ficam no dicionário de cada uma, com link em cada seção.

**Como ler as tabelas**

- **Nulo:** no PostgreSQL, diz se a coluna aceita valor ausente. No DuckDB e no NetCDF, diz se há valor ausente no recorte atual.
- **Chave:** `PK` é a chave primária. Quando aparece em várias colunas, a chave é a combinação delas. `FK →` aponta a tabela referenciada, e `única` marca valores que não se repetem.
- **Onde consultar:** nomes com ponto, como `commerce.orders`, estão no PostgreSQL. As tabelas marcadas com (DuckDB) estão em `data/lab.duckdb`. As marcadas com (NetCDF) são arquivos.

**Como atualizar:** edite este arquivo e envie a mudança ao ramo `main`. O Vercel refaz o site a cada envio. Uma seção nova precisa de uma linha no índice abaixo, com o tema usado nos filtros do site. Para ver antes, rode `python3 -m sql_lab_tools.dictionary` e abra `site/index.html`.

| Seção | Tema | Tabelas |
|---|---|---|
| [Comércio (sintético)](#comércio-sintético) | Comércio e varejo | `commerce.customers`, `commerce.products`, `commerce.orders`, `commerce.order_items`, `commerce.payments`, `commerce.refunds` |
| [Telemetria (sintético)](#telemetria-sintético) | Computação e sensores | `telemetry.sensors`, `telemetry.ingestion_batches`, `telemetry.readings_raw`, `telemetry.reprocessed_receipts` |
| [Finanças e economia (sintético)](#finanças-e-economia-sintético) | Economia e finanças | `finance.portfolios`, `finance.economic_months`, `finance.contracts`, `finance.installments` |
| [Meteorologia (sintético)](#meteorologia-sintético) | Clima | `weather.stations`, `weather.observations` |
| [Oceanografia (sintético)](#oceanografia-sintético) | Oceano | `ocean.points`, `ocean.levels`, `ocean.currents` |
| [Logística e operações (sintético)](#logística-e-operações-sintético) | Transporte | `logistics.nodes`, `logistics.legs`, `logistics.trips`, `logistics.shipments`, `logistics.shipment_stages`, `logistics.events` |
| [Infraestrutura computacional (sintético)](#infraestrutura-computacional-sintético) | Computação e sensores | `infra.hosts`, `infra.services`, `infra.allocations`, `infra.samples`, `infra.probes`, `infra.incidents` |
| [Benchmark e otimização (sintético)](#benchmark-e-otimização-sintético) | Computação e sensores | `benchmark.accounts`, `benchmark.events` |
| [Argo · oceanografia](#argo--oceanografia) | Oceano | `argo.profile_files`, `argo.profiles`, `argo.levels` |
| [BEA · macroeconomia](#bea--macroeconomia) | Economia e finanças | `bea.releases`, `bea.gdp` |
| [BLS CPI-U · preços ao consumidor](#bls-cpi-u--preços-ao-consumidor) | Economia e finanças | `bls_cpi.observations` |
| [ComCat · sismologia](#comcat--sismologia) | Terremotos | `comcat_full.events` |
| [EIA-930 · energia elétrica dos EUA](#eia-930--energia-elétrica-dos-eua) | Energia | `eia930.authorities`, `eia930.balance`, `eia930.generation`, `eia930.interchange` |
| [NASA Exoplanet Archive · astronomia](#nasa-exoplanet-archive--astronomia) | Astronomia | `exoplanets.hosts`, `exoplanets.planets` |
| [GHCN-Daily · chuva e temperatura](#ghcn-daily--chuva-e-temperatura) | Clima | `ghcn_br.stations`, `ghcn_br.observations`, `ghcn_br.daily` |
| [M3 · indústria dos EUA](#m3--indústria-dos-eua) | Economia e finanças | `m3.categories`, `m3.measures`, `m3.observations`, `m3.indicators` |
| [MRTS · varejo dos EUA](#mrts--varejo-dos-eua) | Comércio e varejo | `mrts_full.categories`, `mrts_full.sales` |
| [NHTSA · recalls de veículos](#nhtsa--recalls-de-veículos) | Transporte | `nhtsa.campaigns`, `nhtsa.products` |
| [SEC EDGAR · finanças corporativas](#sec-edgar--finanças-corporativas) | Economia e finanças | `sec.companies`, `sec.filings`, `sec.concepts`, `sec.facts` |
| [TLC · táxis de Nova York](#tlc--táxis-de-nova-york) | Transporte | `tlc.yellow_trips`, `tlc.taxi_zones` |
| [WDI · Banco Mundial](#wdi--banco-mundial) | Economia e finanças | `world_bank.observations` |
| [BTS On-Time · aviação](#bts-on-time--aviação) | Transporte | `bts_flights` |
| [CMS Open Payments · saúde](#cms-open-payments--saúde) | Saúde | `cms_general_payments` |
| [FAF · cargas nos EUA](#faf--cargas-nos-eua) | Transporte | `faf_flows` |
| [Gaia DR3 · astronomia](#gaia-dr3--astronomia) | Astronomia | `gaia_sources` |
| [ICOADS · temperatura do mar](#icoads--temperatura-do-mar) | Oceano | `sst.mean.nc`, `sst.nobs.nc` |
| [OPSD · energia elétrica na Europa](#opsd--energia-elétrica-na-europa) | Energia | `opsd_hourly` |
| [RIPE RIS · redes](#ripe-ris--redes) | Computação e sensores | `ris_updates` |
| [SDSS DR19 · astronomia](#sdss-dr19--astronomia) | Astronomia | `sdss_catalog` |
| [Controle do laboratório](#controle-do-laboratório) | Controle do laboratório | `lab.dataset`, `lab.migrations`, `<fonte>.dataset`, `lab_catalog` |
| [Códigos](#códigos) |  | Flags, categorias e siglas usadas nas colunas |

## Comércio (sintético)

Pedidos de uma loja fictícia em 2024. Valores em reais (BRL) e instantes em UTC. Regras de receita, margem e caixa em [Comércio](data-dictionary.md#comércio).

### `commerce.customers`

Cada linha é um cliente cadastrado.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `customer_id` | bigint | não | PK | Identificador do cliente. |
| `registered_at` | timestamptz | não |  | Instante do cadastro, sempre anterior a 2024. |
| `region` | text | não |  | Região do Brasil: `N`, `NE`, `CO`, `SE` ou `S`. |
| `acquisition_channel` | text | não |  | Canal que trouxe o cliente: `organic` (orgânico), `paid` (mídia paga) ou `referral` (indicação). |

### `commerce.products`

Cada linha é um produto do catálogo.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `product_id` | integer | não | PK | Identificador do produto. |
| `name` | text | não |  | Nome do produto. |
| `category` | text | não |  | Categoria: `casa`, `esporte`, `tecnologia` ou `livros`. |
| `list_price` | numeric(12,2) | não |  | Preço de catálogo, em BRL. O preço cobrado fica em `order_items.unit_price`. |
| `unit_cost` | numeric(12,2) | não |  | Custo de catálogo, em BRL. O custo da venda fica em `order_items.unit_cost`. |

### `commerce.orders`

Cada linha é um pedido.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `order_id` | bigint | não | PK | Identificador do pedido. |
| `customer_id` | bigint | não | FK → `commerce.customers` | Cliente que comprou. |
| `ordered_at` | timestamptz | não |  | Instante da criação do pedido. |
| `status` | text | não |  | Situação: `completed` (venda efetiva), `cancelled` (cancelado) ou `pending` (pendente). |
| `channel` | text | não |  | Canal de venda: `web`, `app` ou `partner` (parceiro). |
| `promised_at` | timestamptz | não |  | Prazo prometido para a entrega. |
| `delivered_at` | timestamptz | sim |  | Instante da entrega. Nulo em pedidos não concluídos. |

### `commerce.order_items`

Cada linha é um item de um pedido.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `order_id` | bigint | não | PK, FK → `commerce.orders` | Pedido a que a linha pertence. |
| `line_no` | smallint | não | PK | Número da linha dentro do pedido. |
| `product_id` | integer | não | FK → `commerce.products` | Produto vendido. Pode se repetir em linhas do mesmo pedido. |
| `quantity` | integer | não |  | Quantidade de unidades. |
| `unit_price` | numeric(12,2) | não |  | Preço por unidade praticado na venda, em BRL. |
| `unit_cost` | numeric(12,2) | não |  | Custo por unidade na data da venda, em BRL. |
| `discount_amount` | numeric(12,2) | não |  | Desconto da linha inteira, em BRL. Não é por unidade. |

### `commerce.payments`

Cada linha é uma tentativa de pagamento.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `payment_id` | bigint | não | PK | Identificador da tentativa. |
| `order_id` | bigint | não | FK → `commerce.orders` | Pedido pago. Pode ter várias tentativas e capturas parciais. |
| `attempted_at` | timestamptz | não |  | Instante da tentativa. |
| `status` | text | não |  | Resultado: `captured` (valor capturado) ou `failed` (falhou, sem movimento de caixa). |
| `amount` | numeric(12,2) | não |  | Valor tentado ou capturado, em BRL. |

### `commerce.refunds`

Cada linha é um estorno.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `refund_id` | bigint | não | PK | Identificador do estorno. |
| `order_id` | bigint | não | FK → `commerce.orders` | Pedido estornado. Pode ter mais de um estorno. |
| `refunded_at` | timestamptz | não |  | Instante do estorno. Pode cair no ano seguinte ao do pedido. |
| `amount` | numeric(12,2) | não |  | Valor devolvido, em BRL. |
| `reason` | text | não |  | Motivo: `service_credit` (crédito de atendimento) ou `delivery_credit` (crédito de entrega). |

## Telemetria (sintético)

Mensagens de sensores com retransmissões, conflitos e lacunas planejadas. Regra de seleção do evento e critérios de validade em [Telemetria](data-dictionary.md#telemetria).

### `telemetry.sensors`

Cada linha é um sensor cadastrado.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `sensor_code` | text | não | PK | Código do sensor, como `S0001`. |
| `site` | text | não |  | Instalação física, de `Site-1` a `Site-4`. |
| `installed_at` | timestamptz | não |  | Instante da instalação. |
| `min_temperature` | numeric(6,2) | não |  | Limite operacional inferior, em °C. |
| `max_temperature` | numeric(6,2) | não |  | Limite operacional superior, em °C. |

### `telemetry.ingestion_batches`

Cada linha é uma janela diária de recepção, em UTC.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `batch_id` | integer | não | PK | Identificador do lote. |
| `opened_at` | timestamptz | não |  | Abertura da janela, à meia-noite UTC, inclusiva. |
| `closed_at` | timestamptz | não |  | Fechamento da janela, na meia-noite UTC seguinte, exclusivo. |

### `telemetry.readings_raw`

Cada linha é uma mensagem recebida, sem correção.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `ingestion_id` | bigint | não | PK | Identificador da recepção. |
| `source_event_id` | text | não |  | Identificador do evento na origem. Repete-se quando há retransmissão ou conflito. |
| `sensor_code` | text | não |  | Código informado na mensagem. Pode não existir em `telemetry.sensors`, por isso não há chave estrangeira. |
| `observed_at` | timestamptz | não |  | Instante da medição no sensor. |
| `received_at` | timestamptz | não |  | Instante da chegada da mensagem. |
| `temperature_c` | numeric(7,2) | sim |  | Temperatura medida, em °C. Pode estar ausente ou ser fisicamente inválida. |
| `battery_pct` | integer | sim |  | Carga da bateria, em porcentagem. Pode estar ausente ou fora de 0 a 100. |
| `batch_id` | integer | sim | FK → `telemetry.ingestion_batches` | Lote em que a mensagem foi recebida. Nulo em cargas de versões antigas. |

### `telemetry.reprocessed_receipts`

Cada linha é uma recepção incluída no reprocessamento de um lote fechado.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `ingestion_id` | bigint | não | PK, FK → `telemetry.readings_raw` | Mensagem bruta reprocessada. |
| `reprocessed_at` | timestamptz | não |  | Instante da primeira inclusão no reprocessamento. |

## Finanças e economia (sintético)

Carteiras de empréstimos em reais com parcelas mensais. Taxas são frações decimais: 0,08 equivale a 8%. Regras de juros, amortização e correção em [Finanças e economia](data-dictionary.md#finanças-e-economia).

### `finance.portfolios`

Cada linha é uma carteira de contratos.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `portfolio_id` | integer | não | PK | Identificador da carteira. |
| `mandate` | text | não |  | Perfil da carteira: `nominal`, `balanced` ou `inflation`, com 20%, 50% e 80% dos contratos corrigidos pelo índice. |
| `currency` | text | não |  | Moeda, sempre `BRL`. |

### `finance.economic_months`

Cada linha é um mês de vigência dos indicadores econômicos.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `valid_from` | date | não | PK | Primeiro dia da vigência, inclusivo. |
| `valid_until` | date | não |  | Fim da vigência, exclusivo. É o primeiro dia do mês seguinte. |
| `regime` | text | não |  | Fase econômica: `stable` (estabilidade), `pressure` (pressão) ou `easing` (alívio). |
| `annual_discount_rate` | numeric(8,6) | não |  | Taxa de desconto nominal efetiva ao ano, em fração decimal. |
| `monthly_inflation` | numeric(8,6) | sim |  | Inflação ante o mês anterior, em fração decimal. Nula no mês-base. |
| `price_index` | numeric(16,8) | não |  | Índice de preços em pontos, com base 100 em janeiro de 2024. |

### `finance.contracts`

Cada linha é um contrato de empréstimo.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `contract_id` | integer | não | PK | Identificador do contrato. |
| `portfolio_id` | integer | não | FK → `finance.portfolios` | Carteira a que o contrato pertence. |
| `kind` | text | não |  | Tipo: `fixed` (prefixado) ou `inflation_linked` (corrigido pela inflação). |
| `originated_on` | date | não |  | Data do desembolso do principal. |
| `matures_on` | date | não |  | Data da última parcela. |
| `term_months` | smallint | não |  | Prazo em meses entre os meses de origem e fim: 6, 9 ou 12. |
| `original_principal` | numeric(14,2) | não |  | Valor emprestado, em BRL. |
| `annual_coupon_rate` | numeric(8,6) | não |  | Taxa de juros efetiva ao ano, em fração decimal. |

### `finance.installments`

Cada linha é uma parcela de um contrato.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `contract_id` | integer | não | PK, FK → `finance.contracts` | Contrato da parcela. |
| `period_no` | smallint | não | PK | Número da parcela, a partir de 1. |
| `accrued_from` | date | não |  | Início da contagem de juros: data de origem ou da parcela anterior. |
| `paid_on` | date | não |  | Data de liquidação da parcela. |
| `base_amortization` | numeric(14,2) | não |  | Principal devolvido, em unidades monetárias da data de origem. |
| `nominal_amortization` | numeric(14,2) | não |  | Principal devolvido, em reais da data de pagamento. |
| `nominal_interest` | numeric(14,2) | não |  | Juros pagos, em reais da data de pagamento. |
| `closing_base_balance` | numeric(14,2) | não |  | Saldo devedor após o pagamento, em unidades monetárias da data de origem. |

## Meteorologia (sintético)

Rede fictícia no hemisfério sul, de 2023 a 2025, com medições a cada duas horas. O dia civil usa UTC−03:00. Regras de uso de cada estado em [Meteorologia](data-dictionary.md#meteorologia).

### `weather.stations`

Cada linha é uma estação meteorológica.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `station_id` | integer | não | PK | Identificador da estação. |
| `station_code` | text | não | única | Código legível, como `MET-001`. |
| `setting` | text | não |  | Ambiente: `coast` (litoral), `interior`, `plateau` (planalto) ou `highland` (serra). |
| `latitude_deg` | numeric(6,3) | não |  | Latitude em graus decimais, negativa ao sul. |
| `longitude_deg` | numeric(6,3) | não |  | Longitude em graus decimais, negativa a oeste. |
| `elevation_m` | integer | não |  | Altitude em metros acima do nível do mar. |

### `weather.observations`

Cada linha é uma observação de uma estação.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `station_id` | integer | não | PK, FK → `weather.stations` | Estação que mediu. |
| `observed_at` | timestamptz | não | PK | Instante da medição e início do intervalo de chuva de duas horas. |
| `temperature_c` | numeric(4,1) | não |  | Temperatura do ar, em °C. Traz o valor bruto inválido quando `quality` é `temperature_error`. |
| `relative_humidity_pct` | numeric(4,1) | não |  | Umidade relativa do ar, de 0 a 100%. |
| `precipitation_mm` | numeric(4,1) | sim |  | Chuva acumulada nas duas horas seguintes, em mm. Zero é medição sem chuva e nulo é medição ausente. |
| `quality` | text | não |  | Estado da observação: `ok`, `rain_missing` (chuva ausente) ou `temperature_error` (temperatura inválida). |

## Oceanografia (sintético)

Campanha de quatro dias em janeiro de 2024, com amostras a cada dois minutos em estuários fictícios. Convenções de nível e direção em [Oceanografia](data-dictionary.md#oceanografia).

### `ocean.points`

Cada linha é um ponto fixo de medição.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `point_id` | integer | não | PK | Identificador do ponto. |
| `transect` | integer | não |  | Transecto que agrupa três pontos do mesmo estuário. |
| `location` | text | não |  | Posição no estuário: `mouth` (boca), `channel` (canal) ou `inner` (interior). |
| `latitude_deg` | numeric(7,4) | não |  | Latitude em graus decimais. |
| `longitude_deg` | numeric(7,4) | não |  | Longitude em graus decimais. |
| `bottom_depth_m` | numeric(4,1) | não |  | Profundidade do fundo, em metros abaixo do zero de referência do nível. |

### `ocean.levels`

Cada linha é um nível da água por ponto e instante.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `point_id` | integer | não | PK, FK → `ocean.points` | Ponto que mediu. |
| `observed_at` | timestamptz | não | PK | Instante da medição, em UTC. |
| `level_m` | numeric(5,3) | não |  | Altura da superfície em metros em relação ao zero de referência. Negativa quando está abaixo dele. |

### `ocean.currents`

Cada linha é uma corrente por ponto, profundidade e instante.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `point_id` | integer | não | PK, FK → `ocean.points` | Ponto que mediu. |
| `depth_m` | smallint | não | PK | Profundidade da medição, em metros abaixo da superfície: 2 ou 8. |
| `observed_at` | timestamptz | não | PK | Instante da medição, em UTC. |
| `east_m_s` | numeric(6,4) | não |  | Componente leste da velocidade, em m/s. Negativa para oeste. |
| `north_m_s` | numeric(6,4) | não |  | Componente norte da velocidade, em m/s. Negativa para sul. |
| `speed_m_s` | numeric(6,4) | não |  | Intensidade da corrente, em m/s. |
| `direction_deg` | numeric(5,2) | não |  | Rumo para onde a água vai, em graus no sentido horário a partir do norte. |

## Logística e operações (sintético)

Distribuição de paletes em redes de quatro pontos, por quatro semanas de janeiro de 2024, em UTC. Regras de despacho e prazo em [Logística e operações](data-dictionary.md#logística-e-operações).

### `logistics.nodes`

Cada linha é um ponto de uma rede.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `node_id` | integer | não | PK | Identificador do ponto. |
| `network` | integer | não |  | Rede a que o ponto pertence. |
| `role` | text | não |  | Papel na rede: `origin` (origem), `hub` (transferência principal), `relay` (entreposto alternativo) ou `destination` (destino). |

### `logistics.legs`

Cada linha é um trecho dirigido entre dois pontos.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `leg_id` | integer | não | PK | Identificador do trecho. |
| `origin_id` | integer | não | FK → `logistics.nodes` | Ponto de partida. |
| `destination_id` | integer | não | FK → `logistics.nodes` | Ponto de chegada. |
| `km` | integer | não |  | Distância percorrida pelo veículo nesse sentido, em km. |

### `logistics.trips`

Cada linha é uma partida de veículo.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `trip_id` | integer | não | PK | Identificador da viagem. |
| `leg_id` | integer | não | FK → `logistics.legs` | Trecho percorrido. |
| `departs_at` | timestamptz | não |  | Instante da saída. |
| `arrives_at` | timestamptz | não |  | Instante da chegada. |
| `capacity` | integer | não |  | Lotação do veículo, em paletes. |

### `logistics.shipments`

Cada linha é uma carga indivisível.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `shipment_id` | integer | não | PK | Identificador da carga. |
| `origin_id` | integer | não | FK → `logistics.nodes` | Ponto de origem. |
| `destination_id` | integer | não | FK → `logistics.nodes` | Destino final. |
| `ready_at` | timestamptz | não |  | Instante em que a carga é liberada para embarque. |
| `due_at` | timestamptz | não |  | Prazo de entrega, inclusivo. |
| `pallets` | integer | não |  | Volume da carga, em paletes. |

### `logistics.shipment_stages`

Cada linha é a viagem usada por uma carga em uma etapa.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `shipment_id` | integer | não | PK, FK → `logistics.shipments` | Carga transportada. |
| `stage` | smallint | não | PK | Etapa: `1` (até a transferência) ou `2` (até o destino). |
| `trip_id` | integer | não | FK → `logistics.trips` | Viagem que levou a carga inteira nessa etapa. |

### `logistics.events` (view)

Cada linha é um marco de embarque ou descarga por carga e etapa.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `shipment_id` | integer | não |  | Carga do evento. |
| `stage` | smallint | não |  | Etapa: `1` ou `2`. |
| `kind` | text | não |  | Tipo do marco: `load` (embarque, na saída da viagem) ou `unload` (descarga, na chegada). |
| `trip_id` | integer | não |  | Viagem associada. |
| `occurred_at` | timestamptz | não |  | Instante do marco. |
| `pallets` | integer | não |  | Volume da carga inteira, em paletes. O mesmo palete aparece em quatro eventos. |

## Infraestrutura computacional (sintético)

Réplicas de dois serviços observadas por sete dias em janeiro de 2024, em intervalos de 15 minutos, em UTC. Regras de demanda e disponibilidade em [Infraestrutura computacional](data-dictionary.md#infraestrutura-computacional).

### `infra.hosts`

Cada linha é um servidor.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `host_id` | integer | não | PK | Identificador do servidor. |
| `zone` | text | não |  | Zona de operação: `east` ou `west`. |
| `cpu_mcpu` | integer | não |  | Capacidade física de CPU, em milinúcleos. 1.000 equivalem a um núcleo. |
| `memory_mib` | integer | não |  | Capacidade física de memória, em MiB. |

### `infra.services`

Cada linha é um serviço lógico.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `service_id` | integer | não | PK | Identificador do serviço. |
| `name` | text | não | única | Nome: `api` ou `ledger` (lançamentos). |

### `infra.allocations`

Cada linha é uma réplica de um serviço em um servidor.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `allocation_id` | integer | não | PK | Identificador da réplica. |
| `host_id` | integer | não | FK → `infra.hosts` | Servidor que hospeda a réplica. |
| `service_id` | integer | não | FK → `infra.services` | Serviço executado. |
| `cpu_limit_mcpu` | integer | não |  | CPU reservada e limite de uso, em milinúcleos. |
| `memory_limit_mib` | integer | não |  | Memória reservada e limite de uso, em MiB. |

### `infra.samples`

Cada linha é uma coleta de métricas por réplica e intervalo.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `allocation_id` | integer | não | PK, FK → `infra.allocations` | Réplica observada. |
| `observed_at` | timestamptz | não | PK | Início do intervalo de 15 minutos. |
| `offered_rps` | integer | não |  | Média de requisições recebidas por segundo no intervalo. |
| `served_rps` | integer | não |  | Média de requisições atendidas por segundo no intervalo. |
| `cpu_mcpu` | integer | não |  | Consumo médio de CPU, em milinúcleos. |
| `memory_mib` | integer | não |  | Consumo médio de memória, em MiB. |
| `latency_ms` | integer | sim |  | Tempo médio de resposta das requisições atendidas, em ms. Nulo quando nada foi atendido. |

### `infra.probes`

Cada linha é uma verificação externa por réplica e intervalo.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `allocation_id` | integer | não | PK, FK → `infra.allocations` | Réplica verificada. |
| `observed_at` | timestamptz | não | PK | Início do intervalo de 15 minutos. |
| `available` | boolean | não |  | `true` se a réplica respondeu. O estado vale para o intervalo inteiro. |

### `infra.incidents`

Cada linha é um episódio de falha ou sobrecarga.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `allocation_id` | integer | não | PK, FK → `infra.allocations` | Réplica afetada. |
| `started_at` | timestamptz | não | PK | Início do episódio, inclusivo. |
| `ended_at` | timestamptz | não |  | Fim do episódio, exclusivo. |
| `kind` | text | não |  | Tipo: `saturation` (saturação) ou `outage` (interrupção). |

## Benchmark e otimização (sintético)

Requisições fictícias para estudar índices e planos de execução. Distribuição por conta em [Benchmark e otimização](data-dictionary.md#benchmark-e-otimização).

### `benchmark.accounts`

Cada linha é uma conta, com ou sem eventos.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `account_id` | integer | não | PK | Identificador da conta, de 1 a 204. |

### `benchmark.events`

Cada linha é uma requisição.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `event_id` | bigint | não | PK | Identificador da requisição. |
| `account_id` | integer | não | FK → `benchmark.accounts` | Conta que fez a requisição. |
| `observed_at` | timestamptz | não |  | Início do minuto da requisição, em UTC. |
| `failed` | boolean | não |  | `true` quando a requisição falhou. |
| `latency_ms` | integer | não |  | Duração em milissegundos, inclusive nas falhas. |
| `response_bytes` | integer | não |  | Tamanho da resposta, em bytes. Zero nas falhas. |

## Argo · oceanografia

Perfis verticais de temperatura e salinidade do Atlântico Sul em 2024, medidos por flutuadores. [Dicionário da fonte](datasets/argo.md)

### `argo.profile_files`

Cada linha é um arquivo NetCDF, com todos os perfis de um flutuador.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `netcdf_file` | text | não | PK | Caminho relativo do NetCDF no snapshot. |
| `dac` | text | não |  | Centro de dados responsável: `aoml`, `bodc`, `coriolis`, `csio`, `incois` ou `meds`. |
| `wmo` | text | não |  | Identificador do flutuador. |

### `argo.profiles`

Cada linha é um perfil vertical do catálogo.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `cycle` | integer | não |  | Número do ciclo de mergulho do flutuador. Um ciclo pode ter mais de um perfil. |
| `direction` | text | não |  | Sentido da medição: `A` (subida) ou `D` (descida). |
| `profile_index` | integer | não | PK | Posição do perfil no arquivo, a partir de 0 (dimensão `N_PROF`). |
| `observed_at` | timestamptz | não |  | Instante do perfil, em UTC. |
| `latitude` | double | não |  | Latitude em graus decimais, negativa ao sul. |
| `longitude` | double | não |  | Longitude em graus decimais, negativa a oeste. |
| `data_mode` | text | sim |  | Modo de processamento: `R` (tempo real), `A` (tempo real com ajuste) ou `D` (revisado, *delayed mode*). |
| `position_qc` | text | sim |  | Flag de qualidade da posição. Ver [flags do Argo](#flags-de-qualidade-do-argo). |
| `time_qc` | text | sim |  | Flag de qualidade do instante. Ver [flags do Argo](#flags-de-qualidade-do-argo). |
| `pressure_levels` | integer | não |  | Níveis com pressão bruta preenchida, com qualquer flag de qualidade. |
| `temperature_levels` | integer | não |  | Níveis com pressão e temperatura brutas preenchidas. |
| `salinity_levels` | integer | não |  | Níveis com pressão e salinidade brutas preenchidas. |
| `adjusted_pressure_levels` | integer | não |  | Níveis com pressão ajustada preenchida. |
| `netcdf_file` | text | não | PK, FK → `argo.profile_files` | Arquivo que contém o perfil. |
| `source_profile` | text | não |  | Arquivo individual do perfil no índice do GDAC. |
| `source_updated_at` | timestamptz | não |  | Última atualização do perfil no índice do GDAC. |

### `argo.levels`

Cada linha é um nível medido de um perfil.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `netcdf_file` | text | não | PK, FK → `argo.profiles` | Arquivo que contém o perfil. |
| `profile_index` | integer | não | PK, FK → `argo.profiles` | Perfil dentro do arquivo. |
| `level_index` | integer | não | PK | Posição do nível no perfil, a partir de 0 (dimensão `N_LEVELS`). |
| `pres` | real | sim |  | Pressão bruta, em decibares. Cresce com a profundidade. |
| `pres_qc` | text | sim |  | Flag de qualidade de `pres`. Ver [flags do Argo](#flags-de-qualidade-do-argo). |
| `pres_adjusted` | real | sim |  | Pressão ajustada, em decibares. |
| `pres_adjusted_qc` | text | sim |  | Flag de qualidade de `pres_adjusted`. |
| `pres_adjusted_error` | real | sim |  | Incerteza da pressão ajustada, em decibares. |
| `temp` | real | sim |  | Temperatura bruta da água, em °C. |
| `temp_qc` | text | sim |  | Flag de qualidade de `temp`. |
| `temp_adjusted` | real | sim |  | Temperatura ajustada, em °C. |
| `temp_adjusted_qc` | text | sim |  | Flag de qualidade de `temp_adjusted`. |
| `temp_adjusted_error` | real | sim |  | Incerteza da temperatura ajustada, em °C. |
| `psal` | real | sim |  | Salinidade prática bruta, descrita como `psu` nos arquivos. |
| `psal_qc` | text | sim |  | Flag de qualidade de `psal`. |
| `psal_adjusted` | real | sim |  | Salinidade prática ajustada. |
| `psal_adjusted_qc` | text | sim |  | Flag de qualidade de `psal_adjusted`. |
| `psal_adjusted_error` | real | sim |  | Incerteza da salinidade ajustada. |

## BEA · macroeconomia

Estimativas sucessivas do PIB real trimestral dos EUA, de 2023 a 2024. [Dicionário da fonte](datasets/bea.md)

### `bea.releases`

Cada linha é uma divulgação do PIB.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `released_on` | date | não | PK | Data da divulgação. |
| `release_quarter` | date | não |  | Primeiro dia do trimestre que motivou a divulgação. |
| `estimate` | text | não |  | Etapa da estimativa: `advance` (inicial), `second` (segunda) ou `third` (terceira). |
| `historical_update` | text | sim |  | Revisão histórica incluída: `comprehensive` (abrangente) ou `annual` (anual). Nulo quando não houve. |
| `reference_year` | smallint | não |  | Ano de referência dos dólares encadeados: 2012 ou 2017. |
| `announcement_url` | text | não |  | Endereço do comunicado oficial. |

### `bea.gdp`

Cada linha é a estimativa de um trimestre em uma divulgação.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `released_on` | date | não | PK, FK → `bea.releases` | Divulgação que trouxe a estimativa. |
| `observed_quarter` | date | não | PK | Primeiro dia do trimestre estimado. |
| `real_gdp_million` | bigint | não |  | PIB real em milhões de dólares encadeados, com ajuste sazonal, em taxa anual. Só é comparável com o mesmo `reference_year`. |
| `annualized_growth_pct` | numeric(6,1) | não |  | Variação do PIB real ante o trimestre anterior, anualizada e com ajuste sazonal, em %. |

## BLS CPI-U · preços ao consumidor

Índice mensal de preços ao consumidor urbano dos EUA, de 2015 a 2024, série `CUUR0000SA0`, sem ajuste sazonal. [Dicionário da fonte](datasets/bls-cpi.md)

### `bls_cpi.observations`

Cada linha é um mês do índice.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `month` | date | não | PK | Primeiro dia do mês de referência. |
| `index_value` | numeric(7,3) | não |  | Nível do índice em pontos. A média de 1982–84 vale 100. |

## ComCat · sismologia

Terremotos de todas as magnitudes no mundo, de 2010 a 2024, do USGS. Os desafios usam os de magnitude 4,5 ou mais, de 2020 a 2024. [Dicionário da fonte](datasets/comcat.md)

### `comcat_full.events`

Cada linha é um terremoto.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `event_id` | text | não | PK | Identificador preferencial do evento no catálogo. |
| `origin_at` | timestamptz | não |  | Instante estimado em que o terremoto começou. |
| `latitude` | double | sim |  | Latitude do epicentro em graus decimais, negativa ao sul. |
| `longitude` | double | sim |  | Longitude do epicentro em graus decimais, negativa a oeste. |
| `depth_km` | double | sim |  | Profundidade estimada, em km. |
| `magnitude` | numeric | sim |  | Magnitude preferencial, na escala de `magnitude_type`. Há nulos e valores como -9,99, que parecem marcar ausência. |
| `magnitude_type` | text | sim |  | Escala ou método da magnitude, como `mb` (ondas de corpo), `ml` (local) e a família `mw` (momento sísmico: `mww`, `mwr`, `mwb`). |
| `station_count` | integer | sim |  | Estações usadas para localizar o evento. |
| `azimuth_gap_deg` | double | sim |  | Maior lacuna angular entre estações vizinhas ao redor do epicentro, em graus. |
| `nearest_station_deg` | double | sim |  | Distância do epicentro à estação mais próxima, em graus de arco. |
| `residual_rms_s` | double | sim |  | Resíduo médio quadrático dos tempos de chegada, em segundos. |
| `network` | text | sim |  | Rede que forneceu a solução preferencial, como `us`, `ak` e `pr`. |
| `updated_at` | timestamptz | não |  | Última atualização do registro na origem. |
| `place` | text | sim |  | Descrição aproximada do local, em inglês. |
| `event_type` | text | não |  | Tipo de evento, sempre `earthquake` neste recorte. |
| `horizontal_error_km` | double | sim |  | Incerteza da posição horizontal, em km. |
| `depth_error_km` | double | sim |  | Incerteza da profundidade, em km. |
| `magnitude_error` | double | sim |  | Incerteza da magnitude, na mesma escala. |
| `magnitude_station_count` | integer | sim |  | Estações usadas para calcular a magnitude. |
| `status` | text | sim |  | Estado da revisão. `reviewed` indica revisão humana. Também há `automatic` e `manual`. |
| `location_source` | text | sim |  | Rede que calculou a localização. |
| `magnitude_source` | text | sim |  | Rede que calculou a magnitude. |

## EIA-930 · energia elétrica dos EUA

Operação horária das autoridades de balanço (os operadores que equilibram oferta e demanda em cada área) em 2024. As medidas são médias horárias em MW. [Dicionário da fonte](datasets/eia930.md)

### `eia930.authorities`

Cada linha é uma autoridade de balanço, informante ou vizinha.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `ba_code` | text | não | PK | Sigla da autoridade. |
| `region_code` | text | sim |  | Região da EIA. Ver [regiões da EIA](#regiões-da-eia). |

### `eia930.balance`

Cada linha é uma hora de uma autoridade informante.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `ba_code` | text | não | PK, FK → `eia930.authorities` | Autoridade informante. |
| `operating_date` | date | não |  | Data operacional local usada pela EIA. |
| `hour_number` | smallint | não |  | Número da hora no dia operacional, de 1 a 25. Dias de mudança de horário têm 23 ou 25 horas. |
| `local_hour_end` | timestamp | não |  | Fim da hora no relógio local, sem fuso. Pode se repetir na volta do horário de verão. |
| `utc_hour_end` | timestamptz | não | PK | Fim da hora, em UTC. |
| `demand_forecast_mw` | integer | sim |  | Previsão de demanda emitida para o dia seguinte, em MW. |
| `demand_mw` | integer | sim |  | Demanda publicada, em MW. |
| `net_generation_mw` | integer | sim |  | Geração líquida publicada, em MW. |
| `total_interchange_mw` | integer | sim |  | Intercâmbio líquido publicado com todos os vizinhos, em MW. Positivo é saída. |
| `valid_interchange_sum_mw` | integer | sim |  | Soma dos intercâmbios que a EIA considera válidos, em MW. |
| `demand_imputed_mw` | integer | sim |  | Demanda imputada pela EIA, em MW. |
| `net_generation_imputed_mw` | integer | sim |  | Geração líquida imputada pela EIA, em MW. |
| `total_interchange_imputed_mw` | integer | sim |  | Intercâmbio total imputado pela EIA, em MW. |
| `demand_adjusted_mw` | integer | sim |  | Demanda ajustada pela EIA, em MW. |
| `net_generation_adjusted_mw` | integer | sim |  | Geração líquida ajustada pela EIA, em MW. |
| `total_interchange_adjusted_mw` | integer | sim |  | Intercâmbio total ajustado pela EIA, em MW. |

### `eia930.generation`

Cada linha é uma categoria de geração por autoridade e hora.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `ba_code` | text | não | PK, FK → `eia930.balance` | Autoridade informante. |
| `utc_hour_end` | timestamptz | não | PK, FK → `eia930.balance` | Fim da hora, em UTC. |
| `fuel_code` | text | não | PK | Fonte de energia. Ver [fontes de geração da EIA](#fontes-de-geração-da-eia). |
| `reported_mw` | integer | sim |  | Geração publicada, em MW. Nula quando não houve valor e zero quando a fonte publicou zero. |
| `imputed_mw` | integer | sim |  | Geração imputada pela EIA, em MW. |
| `adjusted_mw` | integer | sim |  | Geração ajustada pela EIA, em MW. |

### `eia930.interchange`

Cada linha é o fluxo entre uma autoridade e uma vizinha em uma hora.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `ba_code` | text | não | PK, FK → `eia930.balance` | Autoridade informante. |
| `utc_hour_end` | timestamptz | não | PK, FK → `eia930.balance` | Fim da hora, em UTC. |
| `neighbor_ba_code` | text | não | PK, FK → `eia930.authorities` | Autoridade vizinha. |
| `interchange_mw` | integer | sim |  | Fluxo líquido visto por `ba_code`, em MW. Positivo é saída e negativo é entrada. |

## NASA Exoplanet Archive · astronomia

Planetas confirmados fora do Sistema Solar, descobertos entre 2015 e 2024. [Dicionário da fonte](datasets/exoplanets.md)

### `exoplanets.hosts`

Cada linha é um sistema hospedeiro.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `host_name` | text | não | PK | Nome do hospedeiro. |
| `catalog_planet_count` | integer | não |  | Planetas conhecidos no sistema, inclusive os descobertos fora do período do recorte. |
| `distance_pc` | numeric | sim |  | Distância até o sistema, em parsecs. Um parsec equivale a cerca de 3,26 anos-luz. |
| `distance_reference` | text | sim |  | Referência bibliográfica da distância, com a marcação HTML original. |

### `exoplanets.planets`

Cada linha é um planeta confirmado.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `planet_name` | text | não | PK | Nome do planeta. |
| `host_name` | text | não | FK → `exoplanets.hosts` | Sistema hospedeiro. |
| `discovery_year` | integer | não |  | Ano da descoberta. |
| `discovery_method` | text | não |  | Método de descoberta, em inglês, como `Transit` (trânsito) e `Radial Velocity` (velocidade radial). |
| `discovery_facility` | text | sim |  | Instalação ou missão da descoberta. |
| `orbital_period_days` | numeric | sim |  | Duração de uma órbita, em dias. |
| `orbital_period_reference` | text | sim |  | Referência do período, com a marcação HTML original. |
| `radius_earth` | numeric | sim |  | Raio do planeta, em raios da Terra. Pode ser calculado pelo arquivo, e não medido. |
| `radius_reference` | text | sim |  | Referência do raio, com a marcação HTML original. |

## GHCN-Daily · chuva e temperatura

Medições diárias de estações brasileiras, de 1991 a 2020, da NOAA. São todas as brasileiras do período. Os desafios GH01 a GH04 usam as [seis estações de referência](datasets/ghcn.md#estações-de-referência). [Dicionário da fonte](datasets/ghcn.md)

### `ghcn_br.stations`

Cada linha é uma estação.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `station_id` | text | não | PK | Identificador da estação. Os dois primeiros caracteres indicam o país. |
| `name` | text | não |  | Nome no cadastro da NOAA, que pode vir abreviado. |
| `latitude` | numeric | não |  | Latitude em graus decimais, negativa ao sul. |
| `longitude` | numeric | não |  | Longitude em graus decimais, negativa a oeste. |
| `elevation_m` | numeric | sim |  | Altitude, em metros. |
| `wmo_id` | text | sim |  | Código da Organização Meteorológica Mundial, em texto para manter zeros iniciais. |

### `ghcn_br.observations`

Cada linha é uma variável por estação e dia.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `station_id` | text | não | PK, FK → `stations` | Estação que mediu. |
| `observed_on` | date | não | PK | Dia da medição, conforme o calendário da NOAA. |
| `element` | text | não | PK | Variável: `PRCP` (chuva), `TMAX` (temperatura máxima) ou `TMIN` (temperatura mínima). |
| `value_tenths` | integer | sim |  | Valor em décimos de mm ou de °C: 253 equivale a 25,3. Zero de chuva é uma medição e nulo é ausência. |
| `measurement_flag` | varchar(1) | sim |  | Como o valor foi obtido. Ver [flags de medição](#flags-de-medição-do-ghcn). |
| `quality_flag` | varchar(1) | sim |  | Verificação de qualidade em que o valor falhou. Nulo quando não falhou. Ver [flags de qualidade](#flags-de-qualidade-do-ghcn). |
| `source_flag` | varchar(1) | sim |  | Origem do dado. Ver [flags de origem](#flags-de-origem-do-ghcn). |

### `ghcn_br.daily` (view)

Cada linha é uma observação, com o valor também em mm ou °C.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `station_id` | text | não |  | Estação que mediu. |
| `observed_on` | date | não |  | Dia da medição. |
| `element` | text | não |  | Variável: `PRCP`, `TMAX` ou `TMIN`. |
| `value_tenths` | integer | sim |  | Valor original, em décimos. |
| `measurement_flag` | varchar(1) | sim |  | Como o valor foi obtido. |
| `quality_flag` | varchar(1) | sim |  | Verificação de qualidade em que o valor falhou. |
| `source_flag` | varchar(1) | sim |  | Origem do dado. |
| `value` | numeric | sim |  | Valor convertido, em mm ou °C. |
| `unit` | text | não |  | Unidade de `value`: `mm` ou `°C`. |

## M3 · indústria dos EUA

Pedidos, embarques e estoques mensais da indústria de transformação em 87 categorias, de 1992 a setembro de 2026, do Census Bureau. Os desafios usam oito categorias, de 2018 a 2025. [Dicionário da fonte](datasets/m3.md)

### `m3.categories`

Cada linha é uma categoria industrial ou um agregado. As categorias se sobrepõem.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `category_code` | text | não | PK | Código da categoria no M3. Ver [categorias do M3](#categorias-do-m3). |
| `name` | text | não |  | Nome publicado, em inglês. |

### `m3.measures`

Cada linha é uma medida publicada.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `measure_code` | text | não | PK | Código da medida no M3. Ver [medidas do M3](#medidas-do-m3). |
| `name` | text | não |  | Nome publicado, em inglês. |
| `unit` | text | não |  | Unidade: `million USD` (em `m3.observations`), `ratio` ou `percent` (em `m3.indicators`). |

### `m3.observations`

Cada linha é uma estimativa em dólares por mês, categoria, medida e ajuste.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `month` | date | não | PK | Primeiro dia do mês de referência. |
| `category_code` | text | não | PK, FK → `m3.categories` | Categoria industrial. |
| `measure_code` | text | não | PK, FK → `m3.measures` | Medida em dólares: pedidos, embarques ou estoques. |
| `seasonally_adjusted` | boolean | não | PK | `true` com ajuste sazonal e `false` sem ajuste. |
| `value_million_usd` | integer | não |  | Valor estimado, em milhões de dólares correntes. Só novos pedidos podem ser negativos, quando os cancelamentos superam os pedidos do mês. |

### `m3.indicators`

Cada linha é uma razão ou variação percentual publicada, por mês, categoria, medida e ajuste.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `month` | date | não | PK | Primeiro dia do mês de referência. |
| `category_code` | text | não | PK, FK → `m3.categories` | Categoria industrial. |
| `measure_code` | text | não | PK, FK → `m3.measures` | Razão ou variação percentual mensal. |
| `seasonally_adjusted` | boolean | não | PK | `true` com ajuste sazonal e `false` sem ajuste. |
| `value` | numeric | não |  | Valor publicado, arredondado pela fonte, na unidade de `m3.measures`. |

## MRTS · varejo dos EUA

Vendas mensais do varejo em 64 categorias, de 1992 a agosto de 2026, do Census Bureau. Os desafios usam oito categorias, de 2018 a 2024. [Dicionário da fonte](datasets/mrts.md)

### `mrts_full.categories`

Cada linha é uma categoria do varejo ou um total. As categorias se sobrepõem.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `category_code` | text | não | PK | Código da categoria no Census Bureau. Ver [categorias do MRTS](#categorias-do-mrts). |
| `naics_codes` | text | sim |  | Código ou códigos NAICS da categoria. Nulo nos totais e agregados. |
| `name` | text | não |  | Nome publicado, em inglês. |

### `mrts_full.sales`

Cada linha é uma estimativa por mês, categoria e ajuste.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `month` | date | não | PK | Primeiro dia do mês de referência. |
| `category_code` | text | não | PK, FK → `mrts_full.categories` | Categoria do varejo. |
| `seasonally_adjusted` | boolean | não | PK | `true` com ajuste sazonal e `false` sem ajuste. Só 38 categorias têm a versão ajustada. |
| `sales_million_usd` | integer | sim |  | Vendas estimadas, em milhões de dólares correntes. Nulo quando não há valor publicado. |
| `missing_mark` | text | sim |  | Motivo da falta de valor: `S` suprimido por qualidade, `NA` não disponível e `*` sem valor no mês adiantado. |
| `release_stage` | text | não |  | Estágio da estimativa: `revised`, `preliminary` (julho de 2026) ou `advance` (agosto de 2026). |

## NHTSA · recalls de veículos

Campanhas de recall recebidas nos EUA de 2010 a 20/11/2026, com os textos do defeito e os produtos afetados. Os desafios usam as de 2024. [Dicionário da fonte](datasets/nhtsa.md)

### `nhtsa.campaigns`

Cada linha é uma campanha de recall.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `campaign_id` | text | não | PK | Identificador da campanha na NHTSA, com o ano, uma letra para o tipo de produto e um número. Dez campanhas de dezembro de 2021 têm uma letra dentro do número. |
| `received_on` | date | não |  | Data em que a NHTSA recebeu o relatório de defeito. |
| `recall_type` | text | não |  | Tipo de produto: `Vehicle` (veículo), `Equipment` (equipamento), `Tire` (pneu) ou `Child Seat` (cadeirinha). |
| `manufacturer` | text | não |  | Empresa que apresentou o relatório, com o nome da época. A mesma empresa pode ter mais de um nome. |
| `potential_units` | integer | não |  | Unidades potencialmente afetadas pela campanha inteira. A mesma unidade pode estar em mais de uma campanha. |
| `component` | text | não |  | Categoria principal do componente, em inglês. Quando a campanha tem mais de uma, é a primeira em ordem alfabética, como o portal do DOT mostra. |
| `defect_summary` | text | não |  | Texto que descreve o defeito, em inglês. Até meados de 2012 costuma vir todo em maiúsculas. |
| `consequence_summary` | text | não |  | Texto com o risco que o defeito traz. |
| `corrective_action` | text | não |  | Texto com o conserto oferecido e os contatos. |
| `notes` | text | sim |  | Observações do recall. Alguns textos têm marcação HTML. |
| `do_not_drive` | boolean | não |  | Verdadeiro quando há aviso para não dirigir o veículo até o conserto. |
| `park_outside` | boolean | não |  | Verdadeiro quando há aviso para estacionar ao ar livre, pelo risco de incêndio. |
| `initiated_by` | text | sim |  | Quem deu início ao recall: `MFR` (o fabricante), `ODI` (setor de investigação de defeitos da NHTSA) ou `OVSC` (setor que fiscaliza as normas de segurança). |
| `manufacturer_campaign_number` | text | sim |  | Número que o fabricante deu à campanha. |
| `owners_notified_on` | date | sim |  | Data em que o fabricante avisou os donos. Há datas impossíveis, como 1111-11-11. |
| `record_created_on` | date | não |  | Data de criação do registro na NHTSA. |
| `regulation_part` | text | sim |  | Parte do regulamento federal relacionada, quase sempre nula. |
| `safety_standard` | text | sim |  | Número da norma federal de segurança veicular (FMVSS) descumprida, em texto. Nulo quando não há norma informada. |

### `nhtsa.products`

Cada linha é um registro de produto de uma campanha: uma combinação de marca, modelo, ano e componente. Não some `potential_units` depois de juntar com esta tabela, porque o total da campanha se repete em cada produto.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `record_id` | integer | não | PK | Número sequencial do registro no arquivo da NHTSA. |
| `campaign_id` | text | não | FK → `campaigns` | Campanha a que o produto pertence. |
| `make` | text | não |  | Marca do veículo ou equipamento. |
| `model` | text | não |  | Modelo. |
| `model_year` | smallint | sim |  | Ano do modelo. Nulo quando é desconhecido ou não se aplica (`9999` na origem). |
| `component` | text | não |  | Componente completo, com os níveis separados por dois-pontos. |
| `product_manufacturer` | text | não |  | Fabricante do produto, que pode ser diferente de quem apresentou o relatório. |
| `production_began_on` | date | sim |  | Início da fabricação dos produtos afetados. |
| `production_ended_on` | date | sim |  | Fim da fabricação dos produtos afetados. Em 234 registros vem antes do início. |
| `part_name` | text | sim |  | Nome da peça informado pelo fabricante. |
| `part_description` | text | sim |  | Descrição da peça informada pelo fabricante. |
| `part_number` | text | sim |  | Código da peça informado pelo fabricante. |

## SEC EDGAR · finanças corporativas

Todos os fatos financeiros que a Apple e a General Electric entregaram à SEC em formato XBRL, de 2009 a novembro de 2026. Os desafios usam três indicadores anuais, de 2022 a 2024. [Dicionário da fonte](datasets/sec.md)

### `sec.companies`

Cada linha é uma empresa.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `cik` | text | não | PK | Identificador da empresa na SEC, com dez dígitos. |
| `entity_name` | text | não |  | Nome cadastrado na SEC. |

### `sec.filings`

Cada linha é um documento entregue à SEC que publicou pelo menos um fato.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `cik` | text | não | PK, FK → `sec.companies` | Empresa que entregou o documento. |
| `accession` | text | não | PK | Identificador da entrega na SEC. |
| `form` | text | não |  | Tipo do documento: `10-K` (anual), `10-Q` (trimestral), `8-K` (evento), `10-K/A` e `10-Q/A` (retificações), `S-8` ou `424B2` (ofertas de valores mobiliários). |
| `filed` | date | não |  | Data da entrega. |
| `fiscal_year` | smallint | sim |  | Exercício fiscal do documento, segundo a SEC. Não é o exercício de cada fato. |
| `fiscal_period` | text | sim |  | Período fiscal do documento: `Q1`, `Q2`, `Q3`, `Q4` ou `FY` (exercício inteiro). |
| `report_date` | date | sim |  | Encerramento do período do documento. Nulo nas entregas antigas, fora do histórico recente. |
| `primary_document` | text | sim |  | Nome do arquivo principal no EDGAR. Nulo nas entregas antigas, fora do histórico recente. |

### `sec.concepts`

Cada linha é um conceito contábil ou cadastral.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `taxonomy` | text | não | PK | Vocabulário do conceito: `us-gaap` (contabilidade), `dei` (dados da empresa), `invest` (investimentos) ou `ffd` (taxas de oferta). |
| `concept` | text | não | PK | Nome do conceito, como `Assets` (ativos) ou `NetIncomeLoss` (lucro líquido). |
| `label` | text | sim |  | Rótulo oficial, em inglês. |
| `description` | text | sim |  | Definição oficial, em inglês. |

### `sec.facts`

Cada linha é o valor de um conceito para um período em um documento. A combinação das colunas de identificação, com `period_start` nulo ou não, é única.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `cik` | text | não | FK → `sec.filings` | Empresa do fato. |
| `accession` | text | não | FK → `sec.filings` | Documento que publicou o valor. |
| `taxonomy` | text | não | FK → `sec.concepts` | Vocabulário do conceito. |
| `concept` | text | não | FK → `sec.concepts` | Conceito medido. |
| `unit` | text | não |  | Unidade publicada, como `USD`, `USD/shares` (dólares por ação), `shares` (ações) ou `pure` (número sem unidade). |
| `period_start` | date | sim |  | Início do período. Nulo quando o valor é um saldo em uma data. |
| `period_end` | date | não |  | Fim do período ou data do saldo. |
| `value` | numeric | não |  | Valor publicado, na unidade de `unit`. |
| `frame` | text | sim |  | Período de calendário que a SEC atribui ao fato, como `CY2024` ou `CY2024Q3I`. No máximo um fato por empresa, conceito, unidade e período tem esse código. |

## TLC · táxis de Nova York

Corridas de táxi amarelo de 2024. Horários locais de Nova York, sem fuso, e valores em dólares. Os Parquet originais usam os mesmos campos com outra grafia, como `PULocationID`. [Dicionário da fonte](datasets/tlc.md) · [Dicionário oficial](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)

### `tlc.yellow_trips`

Cada linha é um registro de corrida, sem chave única.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `vendorid` | integer | sim |  | Fornecedor do sistema de bordo: `1` Creative Mobile Technologies, `2` Curb Mobility, `6` Myle Technologies ou `7` Helix. |
| `tpep_pickup_datetime` | timestamp | sim |  | Horário em que o taxímetro foi ligado. |
| `tpep_dropoff_datetime` | timestamp | sim |  | Horário em que o taxímetro foi desligado. |
| `passenger_count` | bigint | sim |  | Passageiros no veículo. |
| `trip_distance` | double | sim |  | Distância registrada pelo taxímetro, em milhas. |
| `ratecodeid` | bigint | sim |  | Tarifa no fim da corrida: `1` padrão, `2` JFK, `3` Newark, `4` Nassau ou Westchester, `5` negociada, `6` corrida em grupo ou `99` desconhecida. |
| `store_and_fwd_flag` | text | sim |  | `Y` se o registro ficou guardado no veículo por falta de conexão e `N` se foi enviado na hora. |
| `pulocationid` | integer | sim |  | Zona de embarque. |
| `dolocationid` | integer | sim |  | Zona de desembarque. |
| `payment_type` | bigint | sim |  | Forma de pagamento: `0` *Flex Fare*, `1` cartão de crédito, `2` dinheiro, `3` sem cobrança, `4` contestada, `5` desconhecida ou `6` anulada. |
| `fare_amount` | double | sim |  | Tarifa por tempo e distância, em USD. |
| `extra` | double | sim |  | Adicionais e sobretaxas diversas, em USD. |
| `mta_tax` | double | sim |  | Imposto da MTA, em USD. |
| `tip_amount` | double | sim |  | Gorjeta em cartão, em USD. Gorjetas em dinheiro não entram. |
| `tolls_amount` | double | sim |  | Pedágios da corrida, em USD. |
| `improvement_surcharge` | double | sim |  | Taxa de melhoria cobrada no início da corrida, em USD. |
| `total_amount` | double | sim |  | Total cobrado do passageiro, em USD, sem gorjetas em dinheiro. |
| `congestion_surcharge` | double | sim |  | Sobretaxa de congestionamento do estado de Nova York, em USD. |
| `airport_fee` | double | sim |  | Taxa de embarque nos aeroportos LaGuardia e JFK, em USD. |
| `source_month` | text | sim |  | Mês do arquivo de origem, como `2024-01`. Pode diferir do mês do embarque. |

### `tlc.taxi_zones`

Cada linha é uma zona de táxi.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `locationid` | integer | não | PK | Identificador da zona. É o código usado no embarque e no desembarque. |
| `borough` | text | sim |  | Distrito da cidade, como `Manhattan`. `EWR` é o aeroporto de Newark. |
| `zone` | text | sim |  | Nome da zona. |
| `service_zone` | text | sim |  | Classe de serviço: `Yellow Zone`, `Boro Zone`, `Airports`, `EWR` ou `N/A`. |

## WDI · Banco Mundial

Indicadores anuais de Argentina, Brasil, Chile, Colômbia, México e Peru, de 2000 a 2024. [Dicionário da fonte](datasets/world-bank.md)

### `world_bank.observations`

Cada linha é um indicador por país e ano.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `country_code` | text | não | PK | País em código ISO de três letras: `ARG`, `BRA`, `CHL`, `COL`, `MEX` ou `PER`. |
| `indicator_code` | text | não | PK | Indicador. Ver [indicadores do Banco Mundial](#indicadores-do-banco-mundial). |
| `year` | integer | não | PK | Ano de referência. |
| `value` | numeric | não |  | Valor do indicador, na unidade da série. |

## BTS On-Time · aviação

Voos domésticos dos EUA de outubro de 1987 a dezembro de 1989 e de janeiro de 2000 a outubro de 2026. Os anos de 1990 a 1999 não estão na distribuição do BTS. Os desafios usam as partidas de Chicago (`ORD` e `MDW`) em janeiro e julho de 2024. [Dicionário da fonte](datasets/bts.md)

### `bts_flights` (DuckDB)

Cada linha é um voo programado, identificado pelo mês e por `source_row`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `source_row` | uinteger | não |  | Posição do registro no CSV mensal, a partir de 1. |
| `flight_date` | date | não |  | Data do voo. |
| `carrier_id` | uinteger | não |  | Identificador federal da companhia operadora. |
| `carrier` | varchar | não |  | Código da companhia operadora, como `UA`. |
| `flight_number` | varchar | sim |  | Número do voo. |
| `origin_id` | uinteger | não |  | Identificador do aeroporto de origem, como 13930 (`ORD`). |
| `origin` | varchar | não |  | Código do aeroporto de origem. |
| `destination_id` | uinteger | não |  | Identificador do aeroporto de destino programado. |
| `destination` | varchar | não |  | Código do aeroporto de destino programado, inclusive em voos desviados. |
| `scheduled_departure` | varchar | sim |  | Saída programada do portão, em horário local `HHMM`. |
| `actual_departure` | varchar | sim |  | Saída registrada do portão, em horário local `HHMM`. |
| `departure_delay_min` | smallint | sim |  | Atraso na saída, em minutos. Negativo é antecipação. |
| `scheduled_arrival` | varchar | sim |  | Chegada programada ao portão, no horário local do destino, `HHMM`. |
| `actual_arrival` | varchar | sim |  | Chegada registrada ao portão, no horário local do destino, `HHMM`. |
| `arrival_delay_min` | smallint | sim |  | Atraso na chegada, em minutos. Negativo é antecipação. |
| `cancelled` | utinyint | não |  | `1` se o voo foi cancelado e `0` caso contrário. |
| `cancellation_code` | varchar | sim |  | Motivo do cancelamento, desde junho de 2003: `A` companhia, `B` meteorologia, `C` sistema de aviação ou `D` segurança. |
| `diverted` | utinyint | não |  | `1` se o voo foi desviado e `0` caso contrário. |
| `diversion_reached_destination` | utinyint | sim |  | Em voos desviados desde outubro de 2008, `1` se chegou ao destino programado e `0` se não chegou. |
| `diversion_arrival_delay_min` | smallint | sim |  | Atraso na chegada ao destino após o desvio, em minutos. |
| `origin_city` | varchar | não |  | Cidade de origem, com a sigla do estado. |
| `origin_state` | varchar | sim |  | Sigla do estado de origem. Nulo em voos de territórios, como Porto Rico. |
| `destination_city` | varchar | não |  | Cidade de destino, com a sigla do estado. |
| `destination_state` | varchar | sim |  | Sigla do estado de destino. Nulo em voos de territórios, como Porto Rico. |
| `tail_number` | varchar | sim |  | Matrícula da aeronave, desde 2000. Parte das de 2001 e 2002 veio corrompida da fonte. |
| `distance_miles` | smallint | não |  | Distância entre os aeroportos, em milhas. |
| `scheduled_elapsed_min` | smallint | sim |  | Duração programada, de portão a portão, em minutos. |
| `actual_elapsed_min` | smallint | sim |  | Duração registrada, de portão a portão, em minutos. |
| `air_time_min` | smallint | sim |  | Tempo no ar, em minutos, desde 2000. |
| `taxi_out_min` | smallint | sim |  | Minutos entre a saída do portão e a decolagem, desde 2000. |
| `taxi_in_min` | smallint | sim |  | Minutos entre o pouso e a chegada ao portão, desde 2000. |
| `wheels_off` | varchar | sim |  | Decolagem, em horário local da origem `HHMM`, desde 2000. |
| `wheels_on` | varchar | sim |  | Pouso, em horário local do destino `HHMM`, desde 2000. |
| `carrier_delay_min` | smallint | sim |  | Minutos de atraso atribuídos à companhia, desde junho de 2003. |
| `weather_delay_min` | smallint | sim |  | Minutos de atraso atribuídos ao clima, desde junho de 2003. |
| `nas_delay_min` | smallint | sim |  | Minutos de atraso atribuídos ao sistema de aviação, desde junho de 2003. |
| `security_delay_min` | smallint | sim |  | Minutos de atraso atribuídos à segurança, desde junho de 2003. |
| `late_aircraft_delay_min` | smallint | sim |  | Minutos de atraso atribuídos à chegada tardia da aeronave, desde junho de 2003. |
| `diversion_landings` | utinyint | sim |  | Pousos em aeroportos de desvio, desde outubro de 2008. |
| `diversion_elapsed_min` | smallint | sim |  | Duração do voo desviado que chegou ao destino programado, em minutos. |
| `diversion_distance_miles` | smallint | sim |  | Milhas entre o destino programado e o último aeroporto do desvio. Zero se chegou ao destino. |

## CMS Open Payments · saúde

Pagamentos da indústria a profissionais e hospitais de ensino de Vermont em 2024, fora de pesquisa. [Dicionário da fonte](datasets/cms.md)

### `cms_general_payments` (DuckDB)

Cada linha é um registro declarado, identificado por `record_id`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `record_id` | varchar | não |  | Identificador do registro no CMS. |
| `program_year` | smallint | não |  | Ano do programa, sempre 2024. |
| `recipient_state` | varchar | não |  | Estado do endereço profissional do recebedor, sempre `VT`. |
| `payment_date` | date | não |  | Data do pagamento, ou do primeiro quando o registro reúne vários. |
| `publication_date` | date | não |  | Data da publicação, sempre 30/06/2026. |
| `change_type` | varchar | não |  | Situação ante a publicação anterior: `NEW` (novo), `CHANGED` (alterado) ou `UNCHANGED` (sem alteração). |
| `dispute_status` | varchar | não |  | Se o recebedor contestou o registro. Sempre `No` neste recorte. |
| `delay_in_publication` | varchar | não |  | Se houve pedido de adiamento da publicação. Sempre `No` neste recorte. |
| `recipient_type` | varchar | não |  | Grupo do recebedor: médico, profissional não médico ou hospital de ensino, com o rótulo original em inglês. |
| `recipient_profile_id` | varchar | sim |  | Identificador do profissional no CMS. Nulo para hospitais. |
| `recipient_primary_type` | varchar | sim |  | Tipo de prática do profissional. Nulo para hospitais. |
| `teaching_hospital_id` | varchar | sim |  | Identificador do hospital de ensino. Nulo para profissionais. |
| `payer_id` | varchar | não |  | Identificador da empresa pagadora. |
| `payer_name` | varchar | não |  | Nome da empresa pagadora. |
| `amount_usd` | decimal(15,2) | não |  | Valor total do registro, em USD. |
| `payment_count` | integer | não |  | Pagamentos individuais somados no registro. |
| `payment_nature` | varchar | não |  | Natureza do pagamento, em inglês, como `Food and Beverage` e `Consulting Fee`. |
| `payment_form` | varchar | não |  | Forma: `Cash or cash equivalent` (dinheiro ou equivalente) ou `In-kind items and services` (bens e serviços). |
| `related_product` | varchar | não |  | Se o pagamento está associado a um produto: `Yes` ou `No`. |

## FAF · cargas nos EUA

Fluxos de carga estimados de 2022 com origem ou destino na região de Detroit. [Dicionário da fonte](datasets/faf.md)

### `faf_flows` (DuckDB)

Cada linha é uma combinação das nove dimensões abaixo.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `fr_orig` | varchar | sim |  | Região estrangeira de origem, só em importações. Ver [regiões estrangeiras](#regiões-estrangeiras-do-faf). |
| `dms_orig` | varchar | não |  | Zona dos EUA onde o trecho doméstico começa. Detroit é `261`. |
| `dms_dest` | varchar | não |  | Zona dos EUA onde o trecho doméstico termina. Detroit é `261`. |
| `fr_dest` | varchar | sim |  | Região estrangeira de destino, só em exportações. Ver [regiões estrangeiras](#regiões-estrangeiras-do-faf). |
| `fr_inmode` | utinyint | sim |  | Modo de entrada nos EUA, só em importações. Ver [modos de transporte](#modos-de-transporte-do-faf). |
| `dms_mode` | utinyint | não |  | Modo de transporte dentro dos EUA. Ver [modos de transporte](#modos-de-transporte-do-faf). |
| `fr_outmode` | utinyint | sim |  | Modo de saída dos EUA, só em exportações. Ver [modos de transporte](#modos-de-transporte-do-faf). |
| `sctg2` | varchar | não |  | Mercadoria. Ver [mercadorias do FAF](#mercadorias-do-faf). |
| `trade_type` | utinyint | não |  | Tipo de comércio: `1` doméstico, `2` importação ou `3` exportação. |
| `tons_2022` | decimal(18,6) | não |  | Peso, em milhares de toneladas curtas. Cada uma tem 2.000 libras, cerca de 907 kg. |
| `value_2022` | decimal(18,6) | não |  | Valor, em milhões de dólares constantes de 2022. |

## Gaia DR3 · astronomia

Posição, distância e movimento das fontes na direção das Plêiades. `mas` é milissegundo de arco. [Dicionário da fonte](datasets/gaia.md)

### `gaia_sources` (DuckDB)

Cada linha é uma fonte luminosa, identificada por `source_id`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `source_id` | bigint | não |  | Identificador da fonte no Gaia DR3. |
| `ref_epoch` | double | não |  | Época de referência da posição, sempre 2016.0. |
| `ra` | double | não |  | Ascensão reta, em graus decimais. Equivale à longitude no céu. |
| `dec` | double | não |  | Declinação, em graus decimais. Equivale à latitude no céu. |
| `ra_error` | double | não |  | Incerteza da ascensão reta, em mas. |
| `dec_error` | double | não |  | Incerteza da declinação, em mas. |
| `parallax` | double | sim |  | Paralaxe, em mas. Quanto maior, mais próxima a estrela. Pode ser negativa por erro de medição. |
| `parallax_error` | double | sim |  | Incerteza da paralaxe, em mas. |
| `pmra` | double | sim |  | Movimento próprio em ascensão reta, em mas por ano, já com o fator cosseno da declinação. |
| `pmra_error` | double | sim |  | Incerteza de `pmra`, em mas por ano. |
| `pmdec` | double | sim |  | Movimento próprio em declinação, em mas por ano. |
| `pmdec_error` | double | sim |  | Incerteza de `pmdec`, em mas por ano. |
| `astrometric_params_solved` | smallint | não |  | Tipo da solução: `3` só posição, `31` cinco parâmetros ou `95` cinco parâmetros mais pseudocor. |
| `ruwe` | double | sim |  | Qualidade do ajuste astrométrico, sem unidade. Valores maiores indicam pior ajuste. |
| `duplicated_source` | boolean | não |  | `true` se o processamento encontrou indício de fonte duplicada. |
| `phot_g_mean_mag` | double | sim |  | Magnitude média na banda G. Valores menores são mais brilhantes. |

## ICOADS · temperatura do mar

Médias mensais em células de 2° × 2° do Atlântico Sul, de 2005 a 2014. Cada arquivo NetCDF tem uma variável `sst`. Leia sem aplicar a escala automática. [Dicionário da fonte](datasets/icoads.md)

### `sst.mean.nc` (NetCDF)

Cada linha é uma célula da grade por mês, com a temperatura média.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `time` | float64 | não | eixo | Primeiro dia do mês, em dias desde 01/01/1800. |
| `lat` | float32 | não | eixo | Latitude do centro da célula, em graus, de −15 a −35. |
| `lon` | float32 | não | eixo | Longitude do centro da célula, em graus leste, de 311 a 331. Subtraia 360 para obter de −49 a −29. |
| `sst` | float32 | sim |  | Temperatura média da superfície do mar no mês, em °C. `NaN` é lacuna. |

### `sst.nobs.nc` (NetCDF)

Cada linha é uma célula da grade por mês, com o número de observações.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `time` | float64 | não | eixo | Primeiro dia do mês, em dias desde 01/01/1800. |
| `lat` | float32 | não | eixo | Latitude do centro da célula, em graus. |
| `lon` | float32 | não | eixo | Longitude do centro da célula, em graus leste. |
| `sst` | float32 | sim |  | Número de observações usadas na média do mês. `NaN` é lacuna. |

## OPSD · energia elétrica na Europa

Carga, geração solar e eólica e preço por hora em 2019. [Dicionário da fonte](datasets/opsd.md)

### `opsd_hourly` (DuckDB)

Cada linha é uma hora por zona, identificada por `zone` e `utc_hour`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `zone` | varchar | não |  | Zona de oferta: `DE_LU` (Alemanha e Luxemburgo), `DK_1` (Dinamarca Ocidental) ou `DK_2` (Dinamarca Oriental). |
| `utc_hour` | timestamptz | não |  | Início da hora de entrega, em UTC. |
| `local_hour` | timestamp | não |  | Início da hora no relógio local, sem fuso. Repete-se na volta do horário de verão. |
| `utc_offset_minutes` | smallint | não |  | Diferença entre o horário local e o UTC, em minutos: 60 ou 120. |
| `load_mw` | decimal(18,4) | sim |  | Carga elétrica da zona, em MW. |
| `solar_mw` | decimal(18,4) | não |  | Geração solar, em MW. |
| `wind_mw` | decimal(18,4) | não |  | Geração eólica, em MW. |
| `price_eur_mwh` | decimal(18,4) | sim |  | Preço para entrega no dia seguinte, em EUR/MWh. Pode ser negativo. |

## RIPE RIS · redes

Anúncios e retiradas de rotas BGP vistos em São Paulo em cinco minutos de 1º de janeiro de 2024. [Dicionário da fonte](datasets/ris.md)

### `ris_updates` (DuckDB)

Cada linha é um anúncio ou retirada de um prefixo por um par, sem chave única.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `observed_at` | timestamp | não |  | Instante da observação, em UTC, com resolução de um segundo. |
| `event_type` | varchar | não |  | Tipo: `A` (anúncio de rota) ou `W` (retirada de rota). |
| `peer_ip` | varchar | não |  | Endereço IP do par conectado ao coletor. |
| `peer_asn` | uinteger | não |  | Número do sistema autônomo (ASN) do par. |
| `prefix` | varchar | não |  | Bloco de endereços anunciado ou retirado, em notação CIDR. |
| `as_path` | varchar | sim |  | Sequência de sistemas autônomos até o destino. Nula nas retiradas. |

## SDSS DR19 · astronomia

Espectros de 500 fibras da placa 015166 em duas noites. [Dicionário da fonte](datasets/sdss.md)

### `sdss_catalog` (DuckDB)

Cada linha é um alvo por noite, identificado por `field`, `mjd` e `catalog_id`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `field` | integer | não |  | Número da placa, sempre 15166. |
| `mjd` | integer | não |  | Noite da observação em dia juliano modificado: 59250 ou 59251. |
| `catalog_id` | bigint | não |  | Identificador do alvo no catálogo. |
| `sdss_id` | bigint | não |  | Identificador SDSS do alvo. |
| `target_index` | integer | não |  | Posição do alvo no produto daquela noite. |
| `objtype` | varchar | não |  | Uso da fibra: `QSO` (ciência), `SKY` (céu) ou `SPECTROPHOTO_STD` (padrão de calibração). |
| `class` | varchar | não |  | Classe do melhor ajuste: `GALAXY` (galáxia), `QSO` (quasar) ou `STAR` (estrela). |
| `z` | double | não |  | Desvio para o vermelho (*redshift*) estimado, sem unidade. |
| `z_err` | double | não |  | Incerteza do *redshift*. Os valores negativos da fonte foram mantidos. |
| `zwarning` | bigint | não |  | Máscara de bits com avisos do ajuste. Zero é sem avisos. [Significado dos bits](https://www.sdss.org/dr19/data_access/bitmasks/). |
| `sn_median_all` | double | não |  | Relação sinal-ruído mediana do espectro, sem unidade. |
| `fiber_ra` | double | não |  | Ascensão reta da fibra, em graus decimais. |
| `fiber_dec` | double | não |  | Declinação da fibra, em graus decimais. |
| `wavemin` | double | não |  | Menor comprimento de onda do ajuste, em Å. Os zeros da fonte foram mantidos. |
| `wavemax` | double | não |  | Maior comprimento de onda do ajuste, em Å. |
| `spectrum_file` | varchar | sim |  | Caminho do FITS no snapshot. Nulo quando o espectro não foi baixado. |

## Controle do laboratório

Procedência das cargas, sem dados de estudo.

### `lab.dataset`

Cada linha é um domínio sintético carregado.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `domain` | text | não | PK | Nome do domínio, como `commerce`. |
| `manifest` | jsonb | não |  | Parâmetros da carga em JSON: escala, semente, versão, dimensões e checksum do gerador. |
| `loaded_at` | timestamptz | não |  | Instante da carga. |

### `lab.migrations`

Cada linha é uma migration aplicada.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `name` | text | não | PK | Nome da migration. |
| `checksum` | text | não |  | Checksum do arquivo aplicado. |
| `applied_at` | timestamptz | não |  | Instante da aplicação. |

### `<fonte>.dataset`

Cada linha é o manifesto da fonte real publicada naquele schema.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `singleton` | boolean | não | PK | Sempre `true`. Garante uma única linha por schema. Não existe em `tlc.dataset`. |
| `snapshot_id` | text | não |  | Identificador do snapshot publicado, igual ao nome da pasta em `data/<fonte>/snapshots/`. |
| `manifest` | jsonb | não |  | Parâmetros, URLs, tamanhos, checksums e contagens da carga, em JSON. |
| `published_at` | timestamptz | não |  | Instante da publicação no banco. Não existe em `tlc.dataset`. |

### `lab_catalog` (DuckDB)

Cada linha é uma tabela copiada para `data/lab.duckdb`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `table_name` | varchar | não | PK | Nome da tabela no arquivo. |
| `source` | varchar | não |  | Fonte de origem, como `gaia`. |
| `snapshot_id` | varchar | não |  | Identificador do snapshot copiado. |
| `parquet_file` | varchar | não |  | Parquet de origem. |
| `parquet_bytes` | bigint | não |  | Tamanho do Parquet, em bytes. |
| `parquet_sha256` | varchar | não |  | Checksum SHA-256 do Parquet. |
| `rows` | bigint | não |  | Número de linhas copiadas. |
| `built_at` | timestamptz | não |  | Instante da geração do arquivo. |
## Códigos

Cada tabela traz os códigos definidos pela fonte. Nem todos aparecem no recorte local.

### Flags de qualidade do Argo

Valem para as colunas `_qc` de `argo.profiles` e `argo.levels`. [Manual do Argo](https://oneargo.github.io/argo-format-user-manual/)

| Código | Significado |
|---|---|
| `0` | Sem controle de qualidade |
| `1` | Dado bom |
| `2` | Provavelmente bom |
| `3` | Provavelmente ruim, com possível correção |
| `4` | Dado ruim |
| `5` | Valor alterado |
| `8` | Valor estimado |
| `9` | Valor ausente |

### Flags de qualidade do GHCN

Valem para `quality_flag`. Nos dados do laboratório aparecem `D`, `G`, `I`, `K`, `O` e `S`. [Readme oficial](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)

| Código | Significado |
|---|---|
| nulo | Não falhou em nenhuma verificação |
| `D` | Valor duplicado |
| `G` | Lacuna na distribuição dos valores |
| `I` | Inconsistência interna |
| `K` | Sequência de valores repetidos ou frequentes demais |
| `L` | Duração do período de vários dias |
| `M` | Megaconsistência |
| `N` | Zeros suspeitos (*naught check*) |
| `O` | Valor atípico para o clima local |
| `R` | Diferença excessiva entre dias próximos (*lagged range*) |
| `S` | Inconsistência com estações vizinhas |
| `T` | Inconsistência no tempo |
| `W` | Temperatura alta demais para neve |
| `X` | Fora dos limites físicos |
| `Z` | Marcado em investigação oficial (Datzilla) |

### Flags de medição do GHCN

Valem para `measurement_flag`. Nos dados do laboratório aparece só `D`. [Readme oficial](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)

| Código | Significado |
|---|---|
| nulo | Sem informação de medição |
| `A` | Chuva de um único informe de 6 horas |
| `B` | Chuva somada de dois totais de 12 horas |
| `C` | Chuva somada de três informes de 6 horas |
| `D` | Chuva somada de quatro totais de 6 horas |
| `E` | Chuva de um único informe de 12 horas |
| `F` | Chuva somada de dois informes de 12 horas |
| `G` | Chuva de um informe de 24 horas |
| `H` | Temperatura: extremo das leituras horárias. Chuva: total zero ou sem cálculo, embora tenha havido registro de chuva no dia |
| `I` | A estação não informou chuva nem ocorrência de chuva no dia |
| `K` | Convertido de nós |
| `L` | Temperatura parece defasada em relação à hora informada |
| `O` | Convertido de oitavos de céu (*oktas*) |
| `P` | Ausência presumida como zero |
| `T` | Traço de chuva, neve ou neve acumulada |
| `W` | Convertido do código WBAN de 16 direções do vento |

### Flags de origem do GHCN

Valem para `source_flag`. Nos dados do laboratório aparecem só as origens abaixo. As demais estão no [readme oficial](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt).

| Código | Significado |
|---|---|
| nulo | Sem origem, porque o valor está ausente |
| `I` | Coleção internacional, com dados de fora dos EUA obtidos por contatos pessoais |
| `S` | *Global Summary of the Day*, derivado de informes horários. A NOAA pede cautela com a chuva |

### Regiões da EIA

Valem para `eia930.authorities.region_code`.

| Código | Significado |
|---|---|
| `CAL` | Califórnia |
| `CAN` | Canadá |
| `CAR` | Carolinas |
| `CENT` | Centro |
| `FLA` | Flórida |
| `MEX` | México |
| `MIDA` | Médio Atlântico |
| `MIDW` | Meio-Oeste |
| `NE` | Nova Inglaterra |
| `NW` | Noroeste |
| `NY` | Nova York |
| `SE` | Sudeste |
| `SW` | Sudoeste |
| `TEN` | Tennessee |
| `TEX` | Texas |

### Fontes de geração da EIA

Valem para `eia930.generation.fuel_code`. A EIA mudou as categorias entre os dois semestres de 2024.

| Código | Significado |
|---|---|
| `coal` | Carvão |
| `natural_gas` | Gás natural |
| `nuclear` | Nuclear |
| `petroleum` | Petróleo |
| `other_fuel` | Outras fontes |
| `unknown_fuel` | Fonte desconhecida |
| `hydro_and_pumped_storage` | Hidrelétrica com bombeamento, no primeiro semestre |
| `solar` | Solar, no primeiro semestre |
| `wind` | Eólica, no primeiro semestre |
| `hydro_excluding_pumped_storage` | Hidrelétrica sem bombeamento, no segundo semestre |
| `pumped_storage` | Armazenamento por bombeamento, no segundo semestre |
| `solar_without_storage` | Solar sem bateria integrada, no segundo semestre |
| `solar_with_storage` | Solar com bateria integrada, no segundo semestre |
| `wind_without_storage` | Eólica sem bateria integrada, no segundo semestre |
| `wind_with_storage` | Eólica com bateria integrada, no segundo semestre |
| `battery_storage` | Baterias, no segundo semestre |
| `other_energy_storage` | Outro armazenamento, no segundo semestre |
| `unknown_energy_storage` | Armazenamento desconhecido, no segundo semestre |
| `geothermal` | Geotérmica, no segundo semestre |

### Categorias do M3

Valem para `category_code` em `m3`. A coluna Desafios marca as oito usadas nos enunciados.

| Código | Significado | Desafios |
|---|---|---|
| `MTM` | Total da indústria de transformação | sim |
| `MXT` | Indústria sem equipamentos de transporte |  |
| `MXD` | Indústria sem defesa |  |
| `MTU` | Indústrias com pedidos em carteira |  |
| `MDM` | Bens duráveis | sim |
| `21S` | Produtos de madeira |  |
| `27S` | Produtos minerais não metálicos |  |
| `31S` | Metais primários | sim |
| `31A` | Siderurgia, ferroligas e produtos de aço |  |
| `ANM` | Alumínio e outros metais não ferrosos |  |
| `31C` | Fundições de ferro e aço |  |
| `32S` | Produtos de metal fabricados | sim |
| `33S` | Máquinas | sim |
| `33A` | Máquinas e equipamentos agrícolas |  |
| `33C` | Máquinas para construção |  |
| `33D` | Máquinas para mineração, petróleo e gás |  |
| `33E` | Máquinas industriais |  |
| `33G` | Equipamentos fotográficos |  |
| `33H` | Ventilação, aquecimento, ar-condicionado e refrigeração |  |
| `33I` | Máquinas para trabalhar metais |  |
| `TGP` | Turbinas, geradores e outros equipamentos de transmissão de energia |  |
| `33M` | Equipamentos de movimentação de materiais |  |
| `34S` | Computadores e produtos eletrônicos | sim |
| `34A` | Computadores |  |
| `34B` | Dispositivos de armazenamento |  |
| `34C` | Outros periféricos de computador |  |
| `34D` | Equipamentos de comunicação, exceto defesa |  |
| `34E` | Equipamentos de comunicação para defesa |  |
| `34F` | Equipamentos de áudio e vídeo |  |
| `34G` | Semicondutores e dispositivos relacionados. Só embarques, até março de 2010 |  |
| `34H` | Outros componentes eletrônicos |  |
| `34I` | Equipamentos de busca e navegação, exceto defesa |  |
| `34J` | Equipamentos de busca e navegação para defesa |  |
| `34K` | Instrumentos eletromédicos, de medição e de controle |  |
| `35S` | Equipamentos elétricos, eletrodomésticos e componentes |  |
| `35A` | Equipamentos de iluminação |  |
| `35B` | Eletrodomésticos |  |
| `35C` | Equipamentos elétricos |  |
| `35D` | Baterias |  |
| `36S` | Equipamentos de transporte | sim |
| `36A` | Automóveis |  |
| `36B` | Caminhonetes e utilitários |  |
| `36C` | Caminhões pesados |  |
| `BTP` | Carrocerias, reboques e peças de veículos |  |
| `NAP` | Aeronaves e peças, exceto defesa |  |
| `DAP` | Aeronaves e peças para defesa |  |
| `36Z` | Navios e barcos |  |
| `37S` | Móveis e produtos relacionados |  |
| `39S` | Produtos diversos |  |
| `MNM` | Bens não duráveis | sim |
| `11S` | Alimentos |  |
| `11A` | Moagem de grãos e oleaginosas |  |
| `11B` | Laticínios |  |
| `11C` | Carnes, aves e pescados |  |
| `12S` | Bebidas e fumo |  |
| `12A` | Bebidas |  |
| `12B` | Fumo |  |
| `13S` | Fiação e tecelagem |  |
| `14S` | Artigos têxteis |  |
| `15S` | Vestuário |  |
| `16S` | Couro e produtos relacionados |  |
| `22S` | Papel e derivados |  |
| `22A` | Celulose, papel e papelão |  |
| `22B` | Embalagens de papelão |  |
| `23S` | Impressão |  |
| `24S` | Derivados de petróleo e carvão |  |
| `24A` | Refinarias de petróleo |  |
| `25S` | Produtos químicos |  |
| `25A` | Pesticidas, fertilizantes e outros químicos agrícolas |  |
| `25B` | Produtos farmacêuticos e medicamentos |  |
| `25C` | Tintas, revestimentos e adesivos |  |
| `26S` | Plásticos e borracha |  |
| `CMS` | Materiais de construção |  |
| `ITI` | Tecnologia da informação |  |
| `CRP` | Computadores e produtos relacionados |  |
| `MVP` | Veículos automotores e peças |  |
| `TCG` | Bens de capital |  |
| `NDE` | Bens de capital, exceto defesa |  |
| `NXA` | Bens de capital, exceto defesa e aeronaves |  |
| `DEF` | Bens de capital para defesa |  |
| `COG` | Bens de consumo |  |
| `CDG` | Bens de consumo duráveis |  |
| `CNG` | Bens de consumo não duráveis |  |
| `DXT` | Bens duráveis, exceto transporte |  |
| `DXD` | Bens duráveis, exceto defesa |  |
| `34X` | Equipamentos de comunicação |  |
| `ODG` | Outros bens duráveis |  |

### Medidas do M3

Valem para `measure_code` em `m3`. A coluna Categorias diz quantas têm a medida.

| Código | Significado | Categorias |
|---|---|---|
| `VS` | Valor dos embarques no mês | 87 |
| `NO` | Novos pedidos no mês, descontados os cancelamentos | 52 |
| `UO` | Pedidos em carteira no fim do mês | 50 |
| `TI` | Estoque total no fim do mês | 86 |
| `MI` | Estoque de materiais e suprimentos | 24 |
| `WI` | Estoque de produtos em processo | 24 |
| `FI` | Estoque de produtos acabados | 24 |
| `IS` | Razão entre estoques e embarques | 24 |
| `US` | Razão entre pedidos em carteira e embarques | 9 |
| `MPCVS` | Variação percentual mensal de `VS` | 87 |
| `MPCNO` | Variação percentual mensal de `NO` | 52 |
| `MPCUO` | Variação percentual mensal de `UO` | 50 |
| `MPCTI` | Variação percentual mensal de `TI` | 86 |
| `MPCMI` | Variação percentual mensal de `MI` | 24 |
| `MPCWI` | Variação percentual mensal de `WI` | 24 |
| `MPCFI` | Variação percentual mensal de `FI` | 24 |

### Categorias do MRTS

Valem para `category_code` em `mrts_full`. A coluna Ajuste diz se há versão com ajuste sazonal.

| Código | Significado | Ajuste | Desafios |
|---|---|---|---|
| `44X72` | Total do varejo e dos serviços de alimentação | sim | não |
| `44Y72` | Varejo e alimentação, sem veículos e peças | sim | não |
| `44Z72` | Varejo e alimentação, sem postos de combustível | sim | não |
| `44W72` | Varejo e alimentação, sem veículos, peças e postos | sim | não |
| `44000` | Total do varejo, sem serviços de alimentação | sim | sim |
| `4400A` | Total do varejo, sem veículos e peças | sim | não |
| `4400C` | GAFO: `442`, `443`, `448`, `451`, `452` e `4532` | sim | não |
| `441` | Revendedores de veículos e peças | sim | sim |
| `441X` | Automóveis e outros veículos motorizados | sim | não |
| `4411` | Automóveis | não | não |
| `44111` | Carros novos | não | não |
| `44112` | Carros usados | não | não |
| `4413` | Autopeças, acessórios e pneus | sim | não |
| `4423X` | Móveis, decoração, eletrônicos e eletrodomésticos | sim | não |
| `442` | Móveis e artigos para casa | sim | não |
| `4421` | Móveis | não | não |
| `4422` | Artigos para casa | não | não |
| `44221` | Revestimentos de piso | não | não |
| `442299` | Outros artigos para casa | não | não |
| `443` | Eletrônicos e eletrodomésticos | sim | não |
| `443141` | Eletrodomésticos | não | não |
| `443142` | Eletrônicos | não | não |
| `444` | Materiais de construção e jardinagem | sim | sim |
| `4441` | Materiais de construção | sim | não |
| `44412` | Tintas e papéis de parede | não | não |
| `44413` | Ferragens | não | não |
| `445` | Alimentos e bebidas | sim | sim |
| `4451` | Mercearias e supermercados | sim | não |
| `44511` | Supermercados, sem lojas de conveniência | não | não |
| `4453` | Cerveja, vinho e destilados | sim | não |
| `446` | Saúde e cuidados pessoais | sim | não |
| `44611` | Farmácias | sim | não |
| `447` | Postos de combustível | sim | sim |
| `448` | Roupas e acessórios | sim | sim |
| `4481` | Roupas | sim | não |
| `44811` | Roupas masculinas | sim | não |
| `44812` | Roupas femininas | sim | não |
| `44814` | Roupas para a família | não | não |
| `44819` | Outras lojas de roupas | não | não |
| `4482` | Calçados | sim | não |
| `44831` | Joias | sim | não |
| `451` | Esportes, hobbies, instrumentos musicais e livros | sim | não |
| `45111` | Artigos esportivos | não | não |
| `45112` | Hobbies, brinquedos e jogos | não | não |
| `451211` | Livrarias | não | não |
| `452` | Mercadorias em geral | sim | sim |
| `4522` | Lojas de departamentos | sim | não |
| `45221` | Lojas de departamentos | não | não |
| `4523` | Mercadorias em geral, com clubes de compra e hipermercados | sim | não |
| `452311` | Clubes de compra e hipermercados | sim | não |
| `452319` | Outras lojas de mercadorias em geral | sim | não |
| `453` | Lojas diversas | sim | não |
| `4532` | Papelaria, material de escritório e presentes | não | não |
| `45321` | Papelaria e material de escritório | não | não |
| `45322` | Presentes e lembranças | não | não |
| `45330` | Artigos usados | não | não |
| `454` | Varejistas sem loja física | sim | sim |
| `4541` | Comércio eletrônico e por catálogo | sim | não |
| `45431` | Combustível para aquecimento | sim | não |
| `722` | Serviços de alimentação e bares | sim | não |
| `7224` | Bares | não | não |
| `7225` | Restaurantes e similares | não | não |
| `722511` | Restaurantes com serviço completo | não | não |
| `72251X` | Restaurantes de serviço limitado | não | não |

### Indicadores do Banco Mundial

Valem para `world_bank.observations.indicator_code`.

| Código | Significado |
|---|---|
| `SP.POP.TOTL` | População residente no meio do ano, em pessoas |
| `SP.DYN.LE00.IN` | Expectativa de vida ao nascer, em anos |
| `NY.GDP.PCAP.KD` | PIB por habitante, em dólares constantes de 2015 |

### Modos de transporte do FAF

Valem para `dms_mode`, `fr_inmode` e `fr_outmode` de `faf_flows`.

| Código | Significado |
|---|---|
| `1` | Caminhão |
| `2` | Ferrovia |
| `3` | Navio ou barcaça |
| `4` | Avião, inclusive combinado com caminhão |
| `5` | Múltiplos modos e correio |
| `6` | Duto |
| `7` | Outro ou desconhecido |
| `8` | Sem modo doméstico |

### Regiões estrangeiras do FAF

Valem para `fr_orig` e `fr_dest` de `faf_flows`. As zonas dos EUA estão no arquivo `FAF6_Metadata.xlsx` do snapshot.

| Código | Significado |
|---|---|
| `801` | Canadá |
| `802` | México |
| `803` | Restante das Américas |
| `804` | Europa |
| `805` | África |
| `806` | Sudoeste e centro da Ásia |
| `807` | Leste da Ásia |
| `808` | Sudeste da Ásia e Oceania |

### Mercadorias do FAF

Valem para `faf_flows.sctg2`, na classificação SCTG de dois dígitos.

| Código | Significado |
|---|---|
| `01` | Animais e peixes vivos |
| `02` | Cereais em grão |
| `03` | Outros produtos agrícolas |
| `04` | Ração animal |
| `05` | Carnes e pescados |
| `06` | Produtos de grãos moídos |
| `07` | Outros alimentos |
| `08` | Bebidas alcoólicas |
| `09` | Produtos de tabaco |
| `10` | Pedra para construção |
| `11` | Areias naturais |
| `12` | Cascalho |
| `13` | Minerais não metálicos |
| `14` | Minérios metálicos |
| `15` | Carvão |
| `16` | Petróleo bruto |
| `17` | Gasolina |
| `18` | Óleos combustíveis |
| `19` | Gás natural e outros produtos fósseis |
| `20` | Químicos básicos |
| `21` | Produtos farmacêuticos |
| `22` | Fertilizantes |
| `23` | Outros produtos químicos |
| `24` | Plásticos e borracha |
| `25` | Toras de madeira |
| `26` | Produtos de madeira |
| `27` | Papel e papel-jornal |
| `28` | Artigos de papel |
| `29` | Impressos |
| `30` | Têxteis e couro |
| `31` | Produtos minerais não metálicos |
| `32` | Metais básicos |
| `33` | Artigos de metal |
| `34` | Máquinas |
| `35` | Eletrônicos |
| `36` | Veículos motorizados |
| `37` | Equipamentos de transporte |
| `38` | Instrumentos de precisão |
| `39` | Móveis |
| `40` | Manufaturados diversos |
| `41` | Resíduos e sucata |
| `43` | Carga mista |
