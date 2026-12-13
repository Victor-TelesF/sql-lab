# Desafios

Escolha uma pergunta, explore o banco e registre sua investigação. Os identificadores são estáveis; a ordem não é um roteiro de técnicas. Todos os valores seguem o dicionário, salvo regra explícita no enunciado.

Consulte os [desafios com dados reais](real/README.md) para investigar catálogos sísmicos, viagens de táxi e perfis oceânicos.

Para praticar painéis sobre os mesmos dados, siga a [trilha de Power BI](powerbi/README.md).

## Comércio

O perfil indicado é o menor previsto para a investigação na carga de comércio v3. Nos desafios híbridos, a preparação em SQL alimenta uma segunda etapa de análise. Nos livres, escolha a ferramenta.

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| C01 | fundamentos | Só SQL | small | [Retrato dos clientes](commerce/01-fundamentos/c01.md) |
| C02 | fundamentos | Só SQL | small | [Vendas efetivas](commerce/01-fundamentos/c02.md) |
| C03 | fundamentos | Só SQL | small | [Clientes sem atividade](commerce/01-fundamentos/c03.md) |
| C04 | fundamentos | Só SQL | small | [Pontualidade das entregas](commerce/01-fundamentos/c04.md) |
| C05 | investigação | Só SQL | small | [Resultado mensal](commerce/02-investigacao/c05.md) |
| C06 | investigação | Só SQL | small | [Conciliação por pedido](commerce/02-investigacao/c06.md) |
| C07 | investigação | Só SQL | small | [Recompra em 30 dias](commerce/02-investigacao/c07.md) |
| C08 | investigação | Só SQL | small | [Retenção por coorte](commerce/02-investigacao/c08.md) |
| C09 | investigação | Só SQL | small | [Concentração da receita](commerce/02-investigacao/c09.md) |
| C10 | investigação | Só SQL | small | [Caixa e competência](commerce/02-investigacao/c10.md) |
| C11 | avançado | Só SQL | small | [Distribuição do ticket](commerce/03-avancado/c11.md) |
| C12 | avançado | Híbrido | small | [Relação entre frequência e valor](commerce/03-avancado/c12.md) |
| C13 | avançado | Híbrido | small | [Incerteza na taxa de atraso](commerce/03-avancado/c13.md) |
| C14 | avançado | Só SQL | large | [Histórico com baixa latência](commerce/03-avancado/c14.md) |
| C15 | investigação | Só SQL | small | [Clientes que mudaram de canal](commerce/02-investigacao/c15.md) |
| C16 | investigação | Só SQL | small | [Pedidos após uma recusa](commerce/02-investigacao/c16.md) |
| C17 | investigação | Só SQL | small | [Dependência da categoria líder](commerce/02-investigacao/c17.md) |
| C18 | avançado | Híbrido | small | [Demanda ao longo do ano](commerce/03-avancado/c18.md) |
| C19 | avançado | Híbrido | small | [Ritmo entre compras](commerce/03-avancado/c19.md) |
| C20 | avançado | Híbrido | small | [Dependência dos compradores frequentes](commerce/03-avancado/c20.md) |
| C21 | avançado | Híbrido | small | [Previsão para dezembro](commerce/03-avancado/c21.md) |
| C22 | avançado | Livre | small | [Parecer para a campanha de recompra](commerce/03-avancado/c22.md) |
| C23 | avançado | Livre | small | [Reserva para estornos](commerce/03-avancado/c23.md) |

## Telemetria

Os perfis indicados pressupõem a carga de telemetria v3.

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| T01 | fundamentos | Só SQL | small | [Inventário recebido](telemetry/01-fundamentos/t01.md) |
| T02 | fundamentos | Só SQL | small | [Atrasos de ingestão](telemetry/01-fundamentos/t02.md) |
| T03 | investigação | Só SQL | small | [Relatório de qualidade](telemetry/02-investigacao/t03.md) |
| T04 | investigação | Só SQL | small | [Cobertura dos sensores](telemetry/02-investigacao/t04.md) |
| T05 | investigação | Só SQL | small | [Exposição fora do limite](telemetry/02-investigacao/t05.md) |
| T06 | investigação | Só SQL | small | [Interrupções contínuas](telemetry/02-investigacao/t06.md) |
| T07 | avançado | Só SQL | small | [Variabilidade térmica](telemetry/03-avancado/t07.md) |
| T08 | avançado | Só SQL | small | [Desvios do comportamento recente](telemetry/03-avancado/t08.md) |
| T09 | avançado | Só SQL | small | [Peso dos sensores na média](telemetry/03-avancado/t09.md) |
| T10 | avançado | Só SQL | large | [Consulta de uma janela histórica](telemetry/03-avancado/t10.md) |
| T11 | investigação | Só SQL | small | [Trilha de ingestão](telemetry/02-investigacao/t11.md) |
| T12 | investigação | Só SQL | small | [Conflitos de conteúdo](telemetry/02-investigacao/t12.md) |
| T13 | avançado | Híbrido | small | [Ciclo térmico diário](telemetry/03-avancado/t13.md) |
| T14 | avançado | Híbrido | small | [Prazo para consolidação](telemetry/03-avancado/t14.md) |
| T15 | avançado | Híbrido | small | [Temperatura média durante uma lacuna](telemetry/03-avancado/t15.md) |
| T16 | avançado | Híbrido | small | [Sensibilidade à regra de seleção](telemetry/03-avancado/t16.md) |
| T17 | avançado | Híbrido | medium | [Incerteza da exposição operacional](telemetry/03-avancado/t17.md) |
| T18 | avançado | Livre | small | [Parecer de incidente](telemetry/03-avancado/t18.md) |
| T19 | avançado | Livre | small | [Aceitação do reprocessamento](telemetry/03-avancado/t19.md) |

## Finanças e economia

Os desafios usam a carga sintética de `finance`. Nos híbridos, prepare os dados primeiro em SQL. Nos livres, escolha a ferramenta.

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| F01 | fundamentos | Só SQL | small | [Carteiras e contratos](finance/01-fundamentos/f01.md) |
| F02 | fundamentos | Só SQL | small | [Caixa por mês em 2024](finance/01-fundamentos/f02.md) |
| F03 | fundamentos | Só SQL | small | [Fevereiros de duração diferente](finance/01-fundamentos/f03.md) |
| F04 | fundamentos | Só SQL | small | [Calendário econômico publicado](finance/01-fundamentos/f04.md) |
| F05 | investigacao | Só SQL | small | [Passagem do saldo pela virada do ano](finance/02-investigacao/f05.md) |
| F06 | investigacao | Só SQL | small | [Parcelas das pontas do contrato](finance/02-investigacao/f06.md) |
| F07 | investigacao | Só SQL | small | [Correção do principal durante a deflação](finance/02-investigacao/f07.md) |
| F08 | investigacao | Só SQL | small | [Originações em regimes de juros diferentes](finance/02-investigacao/f08.md) |
| F09 | investigacao | Só SQL | small | [Recebimentos concentrados em um mês](finance/02-investigacao/f09.md) |
| F10 | investigacao | Só SQL | small | [Direitos futuros na mudança de vigência](finance/02-investigacao/f10.md) |
| F11 | investigacao | Só SQL | small | [Caixa em poder de compra comparável](finance/02-investigacao/f11.md) |
| F12 | investigacao | Só SQL | small | [Necessidade histórica de caixa](finance/02-investigacao/f12.md) |
| F13 | avancado | Híbrido | small | [Sensibilidade a uma mudança de taxa](finance/03-avancado/f13.md) |
| F14 | avancado | Híbrido | small | [Retorno realizado e taxa contratada](finance/03-avancado/f14.md) |
| F15 | avancado | Híbrido | small | [Trajetória alternativa de preços](finance/03-avancado/f15.md) |
| F16 | avancado | Híbrido | small | [Prazo de devolução do principal](finance/03-avancado/f16.md) |
| F17 | avancado | Híbrido | small | [Carteiras e sincronização de recebimentos](finance/03-avancado/f17.md) |
| F18 | avancado | Híbrido | small | [Previsão de recebimentos após as originações](finance/03-avancado/f18.md) |
| F19 | avancado | Híbrido | small | [Ordem das carteiras em termos reais](finance/03-avancado/f19.md) |
| F20 | avancado | Híbrido | small | [Custo de uma aproximação de juros](finance/03-avancado/f20.md) |
| F21 | avancado | Híbrido | small | [Preço e desconto sob a mesma referência](finance/03-avancado/f21.md) |
| F22 | avancado | Livre | small | [Nota sobre a mudança do regime econômico](finance/03-avancado/f22.md) |
| F23 | avancado | Livre | small | [Parecer de prontidão do fechamento](finance/03-avancado/f23.md) |

## Meteorologia

Todos os perfis cobrem 2023 a 2025 no mesmo calendário local. O perfil `small` já inclui uma estação de cada ambiente. Os desafios híbridos combinam preparação em SQL e análise científica. Nos livres, escolha a ferramenta.

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| M01 | fundamentos | Só SQL | small | [Onde a rede observa](weather/01-fundamentos/m01.md) |
| M02 | fundamentos | Só SQL | small | [Disponibilidade em fevereiro bissexto](weather/01-fundamentos/m02.md) |
| M03 | fundamentos | Só SQL | small | [Dias secos e chuvosos](weather/01-fundamentos/m03.md) |
| M04 | fundamentos | Só SQL | small | [Quanto a temperatura mudou no mesmo dia](weather/01-fundamentos/m04.md) |
| M05 | investigação | Só SQL | small | [Contraste térmico entre estações do ano](weather/02-investigacao/m05.md) |
| M06 | investigação | Só SQL | small | [Sequências de calor no interior](weather/02-investigacao/m06.md) |
| M07 | investigação | Só SQL | small | [Choveu nos dois lugares?](weather/02-investigacao/m07.md) |
| M08 | investigação | Só SQL | small | [Chuva acumulada em 72 horas](weather/02-investigacao/m08.md) |
| M09 | investigação | Só SQL | small | [Temperatura e altitude em horários comuns](weather/02-investigacao/m09.md) |
| M10 | investigação | Só SQL | small | [Umidade na transição para chuva](weather/02-investigacao/m10.md) |
| M11 | investigação | Híbrido | small | [A hora do maior aquecimento](weather/02-investigacao/m11.md) |
| M12 | avançado | Híbrido | small | [Temperatura e umidade sob condições comparáveis](weather/03-avancado/m12.md) |
| M13 | avançado | Híbrido | small | [Incerteza na frequência de chuva](weather/03-avancado/m13.md) |
| M14 | avançado | Híbrido | small | [Referência térmica sem dados futuros](weather/03-avancado/m14.md) |
| M15 | avançado | Híbrido | small | [Estimativa de chuva em intervalos ausentes](weather/03-avancado/m15.md) |
| M16 | avançado | Híbrido | small | [O pico que uma coleta menos frequente perde](weather/03-avancado/m16.md) |
| M17 | avançado | Livre | small | [Boletim sobre um episódio de calor](weather/03-avancado/m17.md) |
| M18 | avançado | Livre | small | [Parecer antes de publicar o resumo mensal](weather/03-avancado/m18.md) |

## Oceanografia

Os quatro dias da campanha usam UTC. Cada transecto tem uma boca, um canal e um ponto interior, com correntes observadas em duas profundidades. Nos desafios híbridos, prepare os dados em SQL antes da análise científica.

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| O01 | fundamentos | Só SQL | small | [Onde medir a corrente](ocean/01-fundamentos/o01.md) |
| O02 | fundamentos | Só SQL | small | [Os extremos têm hora marcada?](ocean/01-fundamentos/o02.md) |
| O03 | fundamentos | Só SQL | small | [Tempo em cada setor](ocean/01-fundamentos/o03.md) |
| O04 | investigação | Só SQL | small | [Desnível no mesmo instante](ocean/02-investigacao/o04.md) |
| O05 | investigação | Só SQL | small | [Subidas e descidas pela referência](ocean/02-investigacao/o05.md) |
| O06 | investigação | Só SQL | small | [Quando a corrente do canal enfraquece](ocean/02-investigacao/o06.md) |
| O07 | investigação | Só SQL | small | [A virada pelo norte](ocean/02-investigacao/o07.md) |
| O08 | investigação | Só SQL | small | [A coluna d’água gira junta?](ocean/02-investigacao/o08.md) |
| O09 | investigação | Só SQL | small | [Folga sob a quilha](ocean/02-investigacao/o09.md) |
| O10 | investigação | Híbrido | small | [A maré percorre o transecto](ocean/02-investigacao/o10.md) |
| O11 | avançado | Híbrido | small | [A forma da corrente](ocean/03-avancado/o11.md) |
| O12 | avançado | Híbrido | small | [Deslocamento durante um turno](ocean/03-avancado/o12.md) |
| O13 | avançado | Híbrido | small | [O custo de espaçar a coleta](ocean/03-avancado/o13.md) |
| O14 | avançado | Híbrido | small | [Prever um dia de maré](ocean/03-avancado/o14.md) |
| O15 | avançado | Híbrido | small | [O sinal chega ao fundo?](ocean/03-avancado/o15.md) |
| O16 | avançado | Livre | small | [Onde instalar um instrumento direcional](ocean/03-avancado/o16.md) |
| O17 | avançado | Livre | small | [Boletim para uma operação no interior](ocean/03-avancado/o17.md) |

## Logística e operações

As regras de transferência, conservação de carga e capacidade valem também para as propostas de despacho. [Dicionário de logística](../docs/data-dictionary.md#logística-e-operações)

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| L01 | fundamentos | Só SQL | small | [Mapa de conexões](logistics/01-fundamentos/l01.md) |
| L02 | fundamentos | Só SQL | small | [Demanda do dia](logistics/01-fundamentos/l02.md) |
| L03 | fundamentos | Só SQL | small | [Lugares que sobraram](logistics/01-fundamentos/l03.md) |
| L04 | fundamentos | Só SQL | small | [Cumprimento da promessa](logistics/01-fundamentos/l04.md) |
| L05 | investigação | Só SQL | small | [Fila na transferência](logistics/02-investigacao/l05.md) |
| L06 | investigação | Só SQL | small | [Onde está o volume?](logistics/02-investigacao/l06.md) |
| L07 | investigação | Só SQL | small | [Tempo gasto em cada fase](logistics/02-investigacao/l07.md) |
| L08 | investigação | Só SQL | small | [Distância do serviço prestado](logistics/02-investigacao/l08.md) |
| L09 | investigação | Só SQL | small | [O pico se repete?](logistics/02-investigacao/l09.md) |
| L10 | investigação | Só SQL | small | [Último instante para conectar](logistics/02-investigacao/l10.md) |
| L11 | investigação | Só SQL | small | [Quem perdeu a vez?](logistics/02-investigacao/l11.md) |
| L12 | avançado | Híbrido | small | [Recuperar as promessas](logistics/03-avancado/l12.md) |
| L13 | avançado | Híbrido | small | [Menor trabalho de transporte](logistics/03-avancado/l13.md) |
| L14 | avançado | Híbrido | small | [Uma reserva para a manhã](logistics/03-avancado/l14.md) |
| L15 | avançado | Híbrido | small | [Prever a fila da semana](logistics/03-avancado/l15.md) |
| L16 | avançado | Híbrido | small | [Custo de antecipar uma entrega](logistics/03-avancado/l16.md) |
| L17 | avançado | Livre | small | [Parecer sobre o gargalo](logistics/03-avancado/l17.md) |
| L18 | avançado | Livre | small | [Plano de despacho do plantão](logistics/03-avancado/l18.md) |

## Infraestrutura computacional

A semana começa em 1º de janeiro de 2024. As taxas e os horários seguem o [dicionário de infraestrutura](../docs/data-dictionary.md#infraestrutura-computacional).

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| I01 | fundamentos | Só SQL | small | [Reserva por zona](infra/01-fundamentos/i01.md) |
| I02 | fundamentos | Só SQL | small | [Demanda do primeiro turno](infra/01-fundamentos/i02.md) |
| I03 | fundamentos | Só SQL | small | [Quem respondeu à sonda?](infra/01-fundamentos/i03.md) |
| I04 | fundamentos | Só SQL | small | [O buraco no painel](infra/01-fundamentos/i04.md) |
| I05 | investigação | Só SQL | small | [Orçamento de CPU](infra/02-investigacao/i05.md) |
| I06 | investigação | Só SQL | small | [Requisições sem atendimento](infra/02-investigacao/i06.md) |
| I07 | investigação | Só SQL | small | [Antes, durante e depois](infra/02-investigacao/i07.md) |
| I08 | investigação | Só SQL | small | [A latência de quem foi atendido](infra/02-investigacao/i08.md) |
| I09 | investigação | Só SQL | small | [Quanto do incidente afetou a zona?](infra/02-investigacao/i09.md) |
| I10 | investigação | Só SQL | small | [Capacidade que ficou ociosa](infra/02-investigacao/i10.md) |
| I11 | investigação | Só SQL | small | [Dois compromissos de serviço](infra/02-investigacao/i11.md) |
| I12 | avançado | Híbrido | small | [Demanda no último dia](infra/03-avancado/i12.md) |
| I13 | avançado | Híbrido | small | [Quando a latência muda de regime](infra/03-avancado/i13.md) |
| I14 | avançado | Híbrido | small | [O preço de medir de hora em hora](infra/03-avancado/i14.md) |
| I15 | avançado | Híbrido | small | [Limites para a demanda perdida](infra/03-avancado/i15.md) |
| I16 | avançado | Livre | small | [Parecer para o plantão](infra/03-avancado/i16.md) |
| I17 | avançado | Livre | small | [Onde ampliar a reserva?](infra/03-avancado/i17.md) |

## Benchmark e otimização

As janelas usam UTC. A referência para significado e unidades é o [dicionário de benchmark](../docs/data-dictionary.md#benchmark-e-otimização).

| ID | Nível | Modalidade | Perfil mínimo | Pergunta |
|---|---|---|---|---|
| B01 | fundamentos | Só SQL | small | [Contas sem movimento](benchmark/01-fundamentos/b01.md) |
| B02 | fundamentos | Só SQL | small | [Onde se concentra o tráfego?](benchmark/01-fundamentos/b02.md) |
| B03 | fundamentos | Só SQL | small | [Os eventos mais recentes](benchmark/01-fundamentos/b03.md) |
| B04 | fundamentos | Só SQL | small | [Falhas na passagem da meia hora](benchmark/01-fundamentos/b04.md) |
| B05 | investigação | Só SQL | small | [Do primeiro minuto à maior parte da carga](benchmark/02-investigacao/b05.md) |
| B06 | investigação | Só SQL | small | [Atividade em dois plantões](benchmark/02-investigacao/b06.md) |
| B07 | investigação | Só SQL | medium | [Histórico de falhas por hora](benchmark/02-investigacao/b07.md) |
| B08 | investigação | Só SQL | small | [Mesmo pedido, contas diferentes](benchmark/02-investigacao/b08.md) |
| B09 | investigação | Só SQL | medium | [Tráfego na virada do dia](benchmark/02-investigacao/b09.md) |
| B10 | avançado | Só SQL | small | [Quanto custa manter duas alternativas?](benchmark/03-avancado/b10.md) |
| B11 | avançado | Híbrido | small | [Um ganho maior que a oscilação?](benchmark/03-avancado/b11.md) |
| B12 | avançado | Híbrido | medium | [Em que largura muda o desempenho?](benchmark/03-avancado/b12.md) |
| B13 | avançado | Híbrido | small | [Quantas linhas o banco esperava encontrar?](benchmark/03-avancado/b13.md) |
| B14 | avançado | Híbrido | medium | [Quando muda o perfil das chamadas](benchmark/03-avancado/b14.md) |
| B15 | avançado | Livre | small | [Parecer com limite de armazenamento](benchmark/03-avancado/b15.md) |
