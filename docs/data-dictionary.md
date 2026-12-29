# Dicionário de dados

Para procurar uma coluna em qualquer fonte, use o [site do dicionário](https://sql-lab-dicionario.vercel.app) ou o [dicionário consolidado](dicionario-consolidado.md). Para os recortes observacionais, consulte os dicionários no [catálogo de fontes reais](datasets/README.md).

Todos os nomes e valores são sintéticos. Instantes usam UTC. Os valores monetários usam reais (BRL), com duas casas. Cada domínio documenta suas próprias convenções.

## Comércio

O período dos pedidos vai de 2024-01-01 inclusive até 2025-01-01 exclusive. Capturas, entregas e estornos podem ocorrer depois desse intervalo. Datas de cadastro precedem 2024. O modelo comercial desconsidera inflação, câmbio, impostos e frete monetário.

| Tabela | Uma linha representa | Campos e significado |
|---|---|---|
| `commerce.customers` | Um cliente | `customer_id`: identificador; `registered_at`: cadastro; `region`: N, NE, CO, SE ou S; `acquisition_channel`: organic, paid ou referral |
| `commerce.products` | Um produto | `product_id`: identificador; `name`: nome; `category`: categoria; `list_price`: preço de catálogo; `unit_cost`: custo de catálogo |
| `commerce.orders` | Um pedido | `order_id`: identificador; `customer_id`: comprador; `ordered_at`: criação; `status`: completed, cancelled ou pending; `channel`: web, app ou partner; `promised_at`: prazo prometido; `delivered_at`: entrega, ausente em pedidos não concluídos |
| `commerce.order_items` | Uma linha de um pedido | Chave: `order_id`, `line_no`; `product_id`: produto; `quantity`: unidades; `unit_price`: preço histórico unitário; `unit_cost`: custo histórico unitário; `discount_amount`: desconto total da linha |
| `commerce.payments` | Uma tentativa de pagamento | `payment_id`: identificador; `order_id`: pedido; `attempted_at`: instante; `status`: captured ou failed; `amount`: valor tentado/capturado |
| `commerce.refunds` | Um estorno financeiro | `refund_id`: identificador; `order_id`: pedido; `refunded_at`: instante; `amount`: valor; `reason`: motivo |

Um pedido pode conter várias linhas do mesmo produto, tentativas falhas, capturas fracionadas e mais de um estorno. Uma tentativa falha não movimenta caixa. `completed` é a venda efetiva; os demais estados não geram receita. Estornos não retornam estoque nem revertem custos neste domínio.

Venda após descontos: quantidade × preço histórico, menos desconto da linha. Receita líquida do pedido: venda após descontos menos seus estornos. Custo: quantidade × custo histórico. Margem em reais: receita líquida menos custo. Margem percentual: margem em reais dividida pela receita líquida; quando o denominador for zero, o percentual é indefinido.

Quando o enunciado falar em competência do pedido, atribua tudo à data da compra, inclusive estornos posteriores. Quando falar em caixa, use a data de cada movimentação. Todos os estornos registrados são definitivos; não existe um recorte temporal implícito.

### Demanda e frequência na versão 3

O calendário representa uma operação em expansão em 2024, com uma campanha comercial em novembro e demanda ainda elevada em dezembro. A participação de cada mês no total anual de **pedidos criados**, em ordem de janeiro a dezembro, é de 6%, 6%, 6%, 7%, 7%, 7%, 8%, 8%, 8%, 9%, 16% e 12%. Cada perfil cobre o ano inteiro. A evidência de sazonalidade provém do desenho do cenário. Com uma única observação de cada mês, o histórico permite medir o pico e propor hipóteses sobre sua repetição.

Há compradores frequentes, regulares e ocasionais, com frequências médias decrescentes de compra concluída. Parte do cadastro só faz pedidos que acabam cancelados, e pelo menos 10% nunca faz um pedido. Os perfis são propensões do gerador. Não há coluna de segmento no cadastro. A semente varia clientes, instantes, valores e canais, preservando os totais mensais de pedidos. O cenário inclui uma compra de dezembro com estorno em janeiro para investigar o fechamento de caixa.

## Telemetria

| Tabela | Uma linha representa | Campos e significado |
|---|---|---|
| `telemetry.sensors` | Um sensor cadastrado | `sensor_code`: código; `site`: instalação física; `installed_at`: instalação; `min_temperature`, `max_temperature`: limites operacionais em °C |
| `telemetry.ingestion_batches` | Uma janela diária de recepção UTC | `batch_id` é a chave. `opened_at` inclui a meia-noite inicial e `closed_at` exclui a seguinte. A janela final pode ficar vazia. |
| `telemetry.readings_raw` | Uma mensagem recebida | `ingestion_id` identifica a recepção, `source_event_id` identifica o evento na origem e `sensor_code` é o código informado. `observed_at` e `received_at` registram observação e recepção. `temperature_c` mede °C, `battery_pct` mede percentual e `batch_id` aponta para o lote de recepção na v3. |
| `telemetry.reprocessed_receipts` | Uma recepção incluída no reprocessamento de um lote fechado | `ingestion_id` é a chave e referencia a mensagem bruta. `reprocessed_at` registra o instante da primeira inclusão no reprocessamento. |

Temperatura e bateria podem estar ausentes ou inválidas. Uma recepção sempre tem código informado, que pode estar fora do cadastro. A v3 registra o lote de cada recepção. Nas cargas de versões anteriores que passaram pela migration, `batch_id` permanece ausente e as tabelas de lotes e reprocessamento ficam vazias.

O identificador de origem reúne as recepções do mesmo evento. Selecione a recepção de menor instante de recepção e, em empate, a de menor `ingestion_id`. Avalie a validade depois dessa seleção. Uma observação válida tem sensor cadastrado, temperatura entre -40 e 85 °C e bateria entre 0 e 100, com limites inclusivos. Um evento válido pode estar fora dos limites operacionais do sensor.

A cadência esperada é uma observação por sensor a cada 15 minutos desde 2024-01-01 00:00 UTC. A janela esperada tem 800 posições por sensor em `small`, 2.500 em `medium` e 10.000 em `large`; o limite final exclusivo é início + posições × 15 minutos. A janela não termina no último evento recebido. Atraso de ingestão é recepção menos observação.

### Cenários da versão 3

As temperaturas seguem um ciclo diário com valores típicos mais baixos perto das 04:00 UTC e mais altos perto das 16:00 UTC. Uma pequena deriva ascendente, diferenças de instalação e ruído de medição variam o perfil. Excursões fisicamente válidas e valores fisicamente inválidos sustentam investigações distintas. Os quatro locais simulam tempos típicos diferentes de entrega e há recepções tardias de até 18 horas, às quais uma retransmissão pode acrescentar três minutos.

Uma posição esperada pode ficar sem mensagem ou sem leitura válida. A carga tem lacunas isoladas e interrupções planejadas dentro e nas bordas da janela. Uma retransmissão repete a medição, enquanto um conflito traz um valor diferente para o mesmo evento. Há conflitos com empate no instante de recepção e casos em que a primeira recepção tem identificador maior. Uma mesma observação pode chegar antes e depois do fechamento de um lote.

A carga inclui o reprocessamento do primeiro lote. Reprocessar um lote registra cada recepção original no máximo uma vez e mantém o bruto e a seleção canônica. Use os registros de reprocessamento para estudar a execução e a rastreabilidade. As métricas de recepção continuam usando os instantes da entrada bruta.

## Finanças e economia

O domínio `finance` acompanha carteiras sintéticas que emprestam em reais e recebem pagamentos mensais. Os contratos começam entre janeiro de 2024 e dezembro de 2025. A série econômica e os vencimentos vão até dezembro de 2026 em todos os perfis. As datas são civis, sem horário ou ajuste por fins de semana e feriados. As parcelas são liquidadas integralmente na data prevista. O modelo desconsidera tarifas, impostos, inadimplência e pagamentos antecipados.

| Tabela | Grão e chave | Campos e significado |
|---|---|---|
| `finance.portfolios` | Uma carteira por `portfolio_id` | `currency` é BRL. `mandate` vale `nominal`, `balanced` ou `inflation`, com 20%, 50% e 80% dos contratos corrigidos pelo índice, respectivamente. As proporções valem por quantidade. |
| `finance.economic_months` | Uma vigência por `valid_from` | `valid_from` é inclusivo e `valid_until`, exclusivo. `regime` indica a fase econômica. `annual_discount_rate` é a taxa nominal efetiva anual de referência. `monthly_inflation` é a variação em relação ao mês anterior e fica ausente no mês-base. As duas taxas são frações decimais. `price_index` está em pontos, com base 100 em janeiro de 2024. |
| `finance.contracts` | Um contrato por `contract_id`, vinculado à carteira | `kind` vale `fixed` para prefixados e `inflation_linked` para corrigidos. `originated_on` registra o desembolso inicial de `original_principal` em BRL e `matures_on` marca a última parcela. `term_months` é a diferença entre os meses de origem e fim (6, 9 ou 12). `annual_coupon_rate` é a taxa efetiva anual em fração decimal, nominal para prefixados e aplicada ao principal de origem para corrigidos. |
| `finance.installments` | Uma parcela por `(contract_id, period_no)`, em sequência a partir de 1 | `accrued_from` é a origem ou a data da parcela anterior. `paid_on` é a data de liquidação. `base_amortization` é o principal devolvido em unidades monetárias da origem. `closing_base_balance` é o saldo na mesma unidade após o pagamento. `nominal_amortization` e `nominal_interest` são entradas em reais da data de liquidação. Todos os valores monetários têm duas casas. |

### Calendário e regimes

| Vigência | Regime | Desconto nominal anual | Inflação mensal |
|---|---|---:|---:|
| Janeiro a junho de 2024 | Estabilidade (`stable`) | 8% | 0,20% a 0,40% a partir de fevereiro |
| Julho de 2024 a junho de 2025 | Pressão (`pressure`) | 14% | 0,60% a 0,80% |
| Julho de 2025 a dezembro de 2026 | Alívio (`easing`) | 9% | 0,10% a 0,30%, com −0,10% em fevereiro de 2026 |

O índice de cada mês incorpora a variação publicada e é arredondado a oito casas antes do encadeamento seguinte. O nível permanece vigente durante todo o mês, sem interpolação. Os valores são sintéticos. A mudança de regime combina uma nova taxa de referência com uma faixa diferente de inflação, enquanto as taxas dos contratos permanecem válidas até o vencimento.

### Caixa, saldo e precisão

- Na perspectiva da carteira, o principal sai na data de origem. A amortização nominal e os juros nominais entram na data de cada parcela. Use a data efetiva de cada movimento quando o exercício definir um corte de caixa.
- A primeira parcela cai no fim do mês de origem se o contrato começa no dia 15, ou no fim do mês seguinte se começa no último dia. As seguintes caem no fim do mês, com vencimento final no dia 15 ou no último dia do mês previsto. O número de parcelas é o prazo em meses, acrescido de uma nos contratos que começam no dia 15.
- Divida o principal de origem em parcelas de amortização iguais, truncadas ao centavo. Na última parcela, amortize todo o saldo restante. O saldo de fechamento é expresso sempre em unidades monetárias de origem. Em contratos corrigidos, leve a amortização e os juros para reais da data de pagamento pela relação entre os índices vigentes na data de pagamento e na data de origem.
- O juro é composto à taxa efetiva do contrato, sobre o saldo antes da amortização, considerando dias corridos em base de 365. Conte de `accrued_from` inclusive até `paid_on` exclusive, mesmo no ano bissexto. O juro é pago em cada parcela. Arredonde os valores nominais do principal e dos juros separadamente ao centavo mais próximo, com empate afastando-se de zero.
- Para comparar poder de compra, use o índice vigente na data do movimento e o da referência pedida. Nas avaliações por desconto, use a taxa vigente na data de avaliação, mantendo-a constante para o horizonte, salvo cenário explícito. Preserve a precisão nos valores intermediários e arredonde os totais monetários ao centavo na apresentação. [Aritmética decimal no PostgreSQL 17](https://www.postgresql.org/docs/17/datatype-numeric.html)

## Meteorologia

O domínio `weather` representa uma rede sintética no hemisfério sul com quatro tipos de ambiente. Todos os perfis usam o mesmo calendário de 1º de janeiro de 2023 a 31 de dezembro de 2025, incluindo 29 de fevereiro de 2024. A rede usa UTC−03:00 fixo, sem mudanças de horário. A grade local tem 12 posições por dia, de 00h a 22h a cada duas horas.

| Tabela | Grão e chave | Campos e significado |
|---|---|---|
| `weather.stations` | Uma estação por `station_id`, com `station_code` único | `setting` vale `coast` (litoral), `interior` (interior), `plateau` (planalto) ou `highland` (serra). `latitude_deg` e `longitude_deg` são coordenadas sintéticas em graus decimais, negativas ao sul e a oeste. `elevation_m` é a altitude em metros em relação ao nível do mar. |
| `weather.observations` | Uma observação recebida por `(station_id, observed_at)`, vinculada à estação | `observed_at` identifica um instante com fuso. `temperature_c` e `relative_humidity_pct` são medições instantâneas em °C e porcentagem de 0 a 100. `precipitation_mm` é a lâmina de chuva acumulada em milímetros nas duas horas seguintes, incluindo o início e excluindo o fim. Os três valores têm resolução de uma casa decimal. |

Para datas e horas civis, interprete o instante em UTC−03:00. A meia-noite local corresponde a 03h UTC. As 22h locais correspondem a 01h UTC do dia seguinte. Cada acumulado pertence ao período iniciado no horário da observação. Some apenas os intervalos contidos no período pedido. A máxima ou mínima é a maior ou menor temperatura utilizável entre os instantes medidos.

| Estado da posição | Temperatura utilizável | Umidade utilizável | Precipitação utilizável |
|---|---|---|---|
| `ok` | Sim | Sim | Sim |
| `rain_missing` | Sim | Sim | Ausente (`NULL`) |
| `temperature_error` | Inválida, valor bruto retido | Sim | Sim |
| Sem observação na grade | Ausente | Ausente | Ausente |

Zero de precipitação é um intervalo observado sem chuva. Um total diário completo exige valor conhecido nos 12 intervalos. Calcule cobertura de cada variável sobre as posições esperadas, incluindo as posições sem observação. As faixas de aceitação da carga são −50 a 60 °C para temperatura utilizável, 0 a 100% para umidade e 0 a 150 mm por intervalo para precipitação. Os erros controlados de temperatura usam a faixa de 90 a 120 °C.

A série combina variação diária e anual, massas de ar compartilhadas e precipitação que pode ocorrer em várias estações ou ficar localizada. A umidade geralmente sobe nas horas frescas e durante períodos de chuva. As diferenças combinam ambiente, altitude e variação local. [Ciclos diários e umidade relativa no National Weather Service](https://www.weather.gov/lmk/humidity)

## Oceanografia

A campanha sintética cobre de 1 a 4 de janeiro de 2024 em UTC. Cada transecto representa um estuário idealizado. Na ordem da costa para o interior estão a boca (`mouth`), o canal (`channel`) e o ponto interior (`inner`). A grade de dois minutos começa à meia-noite do dia 1 e termina às 23h58 do dia 4. Todas as medições são instantâneas. Nos desafios de duração, uma amostra representa o intervalo até dois minutos depois, com fim exclusivo.

| Relação | Uma linha representa | Campos e unidades |
|---|---|---|
| `ocean.points` | Um ponto fixo, identificado por `point_id` | `transect` agrupa os três locais. Latitude e longitude são graus decimais. `bottom_depth_m` é a distância vertical, positiva para baixo, entre o zero comum de nível e o fundo. |
| `ocean.levels` | Um nível por ponto e instante UTC | `level_m` é a altura da superfície em metros acima do zero comum, com três casas. Valores negativos situam a superfície abaixo da referência. A profundidade total da água é a profundidade cadastrada do fundo somada ao nível. |
| `ocean.currents` | Uma corrente horizontal por ponto, profundidade e instante UTC | `depth_m` indica 2 ou 8 m abaixo da superfície. `east_m_s` e `north_m_s` são componentes assinados em m/s, positivos para leste e norte. `speed_m_s` é a intensidade em m/s. `direction_deg` é o rumo **para onde** a água se move, em graus no sentido horário a partir do norte geográfico. |

Norte corresponde a 0°, leste a 90°, sul a 180° e oeste a 270°. A direção fica no intervalo de 0° inclusivo a 360° exclusivo. Um giro horário pode atravessar o norte. Componentes e intensidade são arredondados separadamente a quatro casas e o rumo, a duas. Todas as correntes têm intensidade positiva. As três séries por ponto têm cobertura completa, sem campos ausentes. Um componente igual a zero é uma medição válida.

O modelo produz uma maré semidiurna idealizada, com propagação para o interior e correntes rotativas que variam com o local e a profundidade. O arredondamento do nível pode produzir preamares ou baixa-mares com várias amostras empatadas. O dicionário usa “preamar” para o máximo local de um ciclo e “baixa-mar” para seu mínimo local.

## Metadados

O schema `lab` registra migrations e o manifesto da carga com escala, semente, dimensões e versão do gerador. Consulte `python3 lab.py status` para saber qual conjunto está ativo.

## Logística e operações

Cada rede distribui paletes de uma origem a um destino por dois corredores dirigidos. O corredor principal passa pelo `hub` e o alternativo passa pelo `relay`. O calendário vai de 1 a 28 de janeiro de 2024, inclusive, em UTC. Cada perfil conserva as quatro semanas e aumenta o número de redes independentes.

| Tabela | Granularidade e chave | Campos e unidades |
|---|---|---|
| `logistics.nodes` | Um ponto por `node_id`. Cada papel ocorre uma vez por rede | `network` identifica a rede e `role` indica origem, hub, entreposto alternativo ou destino (`origin`, `hub`, `relay`, `destination`) |
| `logistics.legs` | Um trecho dirigido por `leg_id` | `origin_id` e `destination_id` são os pontos de partida e chegada. `km` é a distância percorrida pelo veículo nesse sentido |
| `logistics.trips` | Uma partida de veículo por `trip_id` | `leg_id`, saída `departs_at`, chegada `arrives_at` e lotação `capacity` em paletes. Partidas vazias também circulam |
| `logistics.shipments` | Uma carga indivisível por `shipment_id` | Origem `origin_id`, destino final `destination_id`, liberação `ready_at`, prazo inclusivo `due_at` e volume inteiro `pallets` |
| `logistics.shipment_stages` | Uma alocação por carga e etapa, com chave `(shipment_id, stage)` | `stage` vale 1 ou 2. Cada alocação associa uma carga inteira a uma viagem por `trip_id`. Uma viagem pode transportar várias cargas ou circular vazia |
| `logistics.events` (view) | Um marco temporal derivado por carga, etapa e tipo | `load` usa a saída e `unload` usa a chegada da viagem como `occurred_at`. O volume `pallets` vem da carga integral. A série de marcos atende aos cortes de inventário e às análises de fila |

```mermaid
erDiagram
    NODES ||--o{ LEGS : "origem ou destino"
    NODES ||--o{ SHIPMENTS : "origem ou destino"
    LEGS ||--o{ TRIPS : "programa"
    SHIPMENTS ||--|{ SHIPMENT_STAGES : "percorre etapas 1 e 2"
    TRIPS ||--o{ SHIPMENT_STAGES : "transporta"
```

A liberação inicia a espera na origem. A primeira descarga inicia a espera no ponto de transferência. A segunda descarga encerra a entrega. Em qualquer corte de inventário, o novo estado vale desde o instante do evento. Uma carga percorre duas viagens no mesmo dia UTC, sempre inteira, com pelo menos 20 minutos entre a chegada e a partida no ponto comum. O veículo tem uma capacidade própria por partida. O mesmo palete aparece em quatro eventos e conta uma única vez como volume entregue. Todos os campos de negócio são obrigatórios.

O serviço publica cinco partidas por rede e dia. A viagem da origem ao hub sai às 07h com 24 vagas. Do hub ao destino há 12 vagas às 09h e outras 12 às 14h. Pelo entreposto alternativo há 12 vagas em cada trecho, com saídas às 07h30 e às 10h30. A demanda aumenta às quintas e sextas. No despacho observado, o hub embarca suas cargas em ordem de liberação. O prazo é meio-dia ou 16h do mesmo dia. Atraso corresponde aos minutos após a promessa. Uma entrega exatamente no limite é pontual.

Nos cenários de despacho, use os instantes publicados para cada viagem, inclusive as chegadas. Uma proposta abrange todas as expedições da origem naquele dia, com exatamente uma primeira e uma segunda viagem por carga. O prazo é uma restrição obrigatória quando o enunciado exige pontualidade integral. O trabalho de transporte é medido em palete-quilômetros, pelo volume transportado multiplicado pela distância percorrida em cada trecho.

## Infraestrutura computacional

A campanha cobre de 1º a 7 de janeiro de 2024 em UTC. Cada horário abre um intervalo de 15 minutos. O fim de uma janela é exclusivo. As reservas são fixas durante os sete dias. Cada host tem uma réplica da API e uma do serviço de lançamentos (`ledger`). A réplica é a unidade observada. Cada requisição pertence a uma única réplica.

| Relação | Granularidade e chave | Grandezas |
|---|---|---|
| `infra.hosts` | Um host por `host_id` | `zone` identifica a zona de operação. `cpu_mcpu` e `memory_mib` são as capacidades físicas em milinúcleos e MiB |
| `infra.services` | Um serviço lógico por `service_id` | `name` identifica o serviço em todas as zonas |
| `infra.allocations` | Uma réplica por `allocation_id`, única por host e serviço | `cpu_limit_mcpu` e `memory_limit_mib` são recursos reservados e limites de uso. A diferença entre capacidade física e reservas fica disponível para expansão |
| `infra.samples` | Uma observação do coletor por réplica e `observed_at` | `offered_rps` e `served_rps` são taxas médias de requisições oferecidas e atendidas por segundo no intervalo. `cpu_mcpu` e `memory_mib` são consumo médio. `latency_ms` é o tempo médio de resposta das requisições atendidas |
| `infra.probes` | Uma verificação externa por réplica e `observed_at` | `available` indica se a réplica respondeu. A sonda tem cobertura completa e o estado vale para o intervalo inteiro |
| `infra.incidents` | Um episódio por réplica e `started_at` | `ended_at` encerra o episódio. `kind` distingue saturação (`saturation`) e interrupção (`outage`). Cada episódio admite comparação com intervalos adjacentes de igual duração |

Um núcleo equivale a 1.000 milinúcleos e cada intervalo dura 900 segundos. A demanda acima do atendimento representa requisições recusadas naquele intervalo. O modelo não acumula fila entre intervalos. A saturação pode elevar a latência enquanto a sonda continua recebendo respostas. Na interrupção, a demanda oferecida continua mensurável, o atendimento cai a zero e a latência média fica ausente. Quando o coletor perde um intervalo, a linha inteira de métricas fica ausente. A sonda continua disponível para avaliar o estado da réplica.

Somar taxas simultâneas produz a taxa do grupo. Para expressar duração agregada, um intervalo em duas réplicas representa 30 minutos-réplica e 15 minutos de relógio. Em comparações diárias, use a data UTC do início. Calcule com a precisão disponível e arredonde percentuais, taxas médias e latências apenas na apresentação, a duas casas decimais.

## Benchmark e otimização

A fonte v1 registra 100 eventos por minuto desde 1º de janeiro de 2024 às 00h00 UTC. A janela inclui o início e exclui o fim. Instantes repetidos representam eventos distintos ocorridos no mesmo minuto.

| Relação | Granularidade e chave | Grandezas |
|---|---|---|
| `benchmark.accounts` | Uma conta por `account_id` | O cadastro inclui contas sem eventos |
| `benchmark.events` | Uma requisição sintética por `event_id` | `account_id` referencia o cadastro. `observed_at` é o início do minuto em UTC. `failed` indica falha. `latency_ms` mede a duração em milissegundos, inclusive em falhas. `response_bytes` é o tamanho inteiro da resposta transmitida |

As contas 1, 2 e 3 concentram 60%, 15% e 5% dos eventos. Cada conta de 4 a 203 aparece uma vez em cada bloco de dez minutos e representa 0,1% da carga. A conta 204 fica inativa. Uma falha por minuto, sempre na conta 1, representa 1% dos eventos. Uma falha dura de 250 a 429 ms e transmite zero bytes. Os demais eventos duram de 20 a 199 ms e transmitem de 128 a 8.191 bytes. Todos os campos são obrigatórios.

| Perfil | Contas | Eventos | Minutos |
|---|---:|---:|---:|
| `small` | 204 | 20.000 | 200 |
| `medium` | 204 | 500.000 | 5.000 |
| `large` | 204 | 4.000.000 | 40.000 |

A semente varia as latências, o volume transmitido e qual evento da conta 1 falha em cada minuto. A grade e as seletividades permanecem fixas. O gerador emite os eventos em ordem temporal. Em históricos do mais recente ao mais antigo, o maior `event_id` vem primeiro dentro do mesmo minuto. Somente as chaves primárias recebem índices na carga inicial. [Protocolo de medição](benchmark.md)
