# Dicionário de dados

Todos os nomes e valores são sintéticos. Instantes usam UTC; dinheiro usa reais (BRL), com duas casas. Não há inflação, câmbio, impostos ou frete monetário. Não interprete os dados como uma amostra representativa do mundo real.

## Comércio

Período dos pedidos: 2024-01-01 inclusive até 2025-01-01 exclusive. Capturas, entregas e estornos podem ocorrer depois desse intervalo. Datas de cadastro precedem 2024.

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

## Telemetria

| Tabela | Uma linha representa | Campos e significado |
|---|---|---|
| `telemetry.sensors` | Um sensor cadastrado | `sensor_code`: código; `site`: instalação física; `installed_at`: instalação; `min_temperature`, `max_temperature`: limites operacionais em °C |
| `telemetry.readings_raw` | Uma mensagem recebida | `ingestion_id`: identificador da recepção; `source_event_id`: identificador do evento na origem; `sensor_code`: código informado; `observed_at`: observação; `received_at`: recepção; `temperature_c`: °C; `battery_pct`: bateria percentual |

`readings_raw` é uma fonte bruta: seus campos podem estar ausentes, inválidos ou repetidos. Não há vínculo obrigatório entre o código informado e o cadastro.

O identificador de origem identifica globalmente o mesmo evento. Para análises que pedirem eventos canônicos, mantenha a recepção mais antiga; em empate, a de menor `ingestion_id`. Evento válido: sensor cadastrado, temperatura presente entre -40 e 85 °C, inclusive, e bateria presente entre 0 e 100, inclusive. Um evento válido pode estar fora dos limites operacionais do sensor.

A cadência esperada é uma observação por sensor a cada 15 minutos desde 2024-01-01 00:00 UTC. A janela esperada tem 800 posições por sensor em `small`, 2.500 em `medium` e 10.000 em `large`; o limite final exclusivo é início + posições × 15 minutos. A janela não termina no último evento recebido. Atraso de ingestão é recepção menos observação.

## Metadados

O schema `lab` registra migrations e o manifesto da carga (escala, semente, dimensões e versão do gerador). Não contém gabaritos. Consulte `python3 lab.py status` para saber qual conjunto está ativo.
