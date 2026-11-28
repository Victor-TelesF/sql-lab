# Operação e extensão

Este guia cobre os domínios sintéticos. A [operação das fontes reais](datasets/operations.md) cobre o ambiente científico, snapshots e publicação.

## Organização

```text
migrations/                    metadados do laboratório
domains/<dominio>/migrations/   DDL versionado do domínio
seeds/                         geradores determinísticos
challenges/<dominio>/<nivel>/  perguntas e regras de negócio
docs/                          significado dos dados e operação
validation/                    verificações independentes do gerador
tests/                         testes da infraestrutura
workspace/                     arquivos temporários e relatórios locais
investigation/                 consultas exploratórias, notebooks e anotações versionados
solutions/                     resoluções próprias versionadas
```

## Decisão de arquitetura

Status: adotada em 2026-11-26. Um PostgreSQL 17 com schemas separados atende ao estudo local sem serviços adicionais. O gerador usa somente a biblioteca padrão de Python e carrega via COPY em uma transação. A alternativa de CSVs versionados aumenta o repositório e dificulta escalas; uma aplicação web seria custo adicional sem melhorar a investigação SQL.

A consequência é que o terminal requer Python e Docker, mas não um ambiente Python com dependências. PostgreSQL 17 foi mantido pela compatibilidade com o ambiente existente; a imagem acompanha correções da série. O conjunto lógico é reproduzível por versão do gerador, escala e semente; tempos e planos de execução dependem da versão, máquina, cache e índices.

## Acrescentar um domínio

1. Crie `domains/<nome>/migrations/001_initial.sql` com schema próprio, chaves e regras estruturais. Arquivos são ordenados pelo nome dentro de cada domínio.
2. Crie um módulo em `seeds/` com seus perfis em `SCALES` e os geradores em `TABLES`. Cada entrada de tabela declara a função geradora e as colunas do `COPY` na ordem emitida. Registre o módulo em `seeds/registry.py`. Use identificadores SQL internos fixos.
3. Documente o domínio no dicionário, acrescente os desafios e um bloco em `validation/integrity.sql` que confira seu manifesto e suas tabelas quando o seletor pedir esse domínio ou todos.
4. Em um banco descartável, execute `python3 lab.py up --domain <nome>`. Repita ao lado de um domínio já instalado e confira os dados e o manifesto dos dois.

Migrations aplicadas são imutáveis: crie `002_...sql` para evoluir. O executor registra SHA-256, recusa edição de migrations já aplicadas e serializa operações com um bloqueio transacional. Todo o lote de migrations é atômico. Não use comandos incompatíveis com transação, nem comandos do cliente psql nas migrations. Cada domínio precisa poder ser migrado em uma base vazia.

Mantenha enunciados sem nomes de funções SQL, esboços de consulta, pistas de implementação ou respostas. Inclua período, população, unidade, denominador, tratamento de empates/ausências e tolerâncias quando forem necessários para uma resposta verificável. Gabaritos futuros devem ser distribuídos separadamente ou mantidos em `solutions/`, nunca importados pelo fluxo normal.

## Dados e isolamento

O Compose usa o projeto `sql-lab-investigative`, volume próprio e porta local 5502. Isso evita reutilizar o volume do antigo projeto `sql-lab` e o serviço Nexus Cloud na porta 5500. Não reutilize volumes de outra versão principal do PostgreSQL. Alterar as credenciais em `.env` não altera um volume já inicializado.

`seed --replace` é deliberadamente explícito. Não há comando de apagar volume na ferramenta. Dados gerados não entram no Git. Antes de substituir dados com estudos próprios, exporte o que quiser preservar. Os comandos do laboratório preservam `investigation/`, `solutions/`, `workspace/` e `.env`.

Desde o lote 1, `lab.dataset` identifica cada carga pelo domínio, perfil, dimensões, semente e SHA-256 do módulo gerador e de `seeds/common.py`. Alterar um gerador afeta a identidade do seu domínio. Alterar as funções compartilhadas afeta todos os domínios. Ao abrir uma base da revisão `01aa79ee4a04`, `migrate`, `seed` ou `up` converte o manifesto global conhecido para duas linhas e conserva a data de carga original. A conversão também ocorre com `--domain`, pois o registro antigo descreve comércio e telemetria. Finanças ganha seu manifesto na primeira carga do domínio. Um manifesto legado desconhecido interrompe a transação.

A carga consulta os manifestos sob o mesmo bloqueio transacional que protege o `COPY`. Quando a configuração já está instalada, a sessão encerra antes de gerar linhas ou executar `ANALYZE`. Para uma carga nova, Python envia as linhas ao PostgreSQL por entrada padrão, com colunas explícitas por tabela. Operações concorrentes aguardam o bloqueio e reavaliam os manifestos. Uma substituição conjunta usa uma só transação.

Os únicos índices iniciais são os de chaves primárias. Isso deixa espaço para os desafios de desempenho. Depois de experimentar índices, `seed --replace` preserva os índices; para comparar com a base original, use um projeto Compose e volume de teste separados.

## Verificação

```bash
python3 -m unittest discover -s tests -v
python3 lab.py validate
```

Os testes unitários não precisam do Docker. O teste de integração cria um projeto Docker exclusivo e descarta **somente seu volume de teste** ao final:

```bash
python3 tests/integration.py
```

Para medir os oito domínios carregados juntos, execute a campanha com um volume descartável novo por perfil:

```bash
python3 tests/phase_one_acceptance.py --report workspace/acceptance/phase-one.json
```

O relatório registra contagens por tabela, tamanho dos dados e índices no PostgreSQL, duração das etapas e picos da campanha. A carga transmite as linhas ao PostgreSQL por entrada padrão. O pico amostral de `PGDATA` inclui WAL e arquivos temporários em uso. A escrita temporária acumulada é uma métrica separada. Para experimentos acima de `large`, defina a carga e o objetivo antes de rodar em projeto isolado. [Resultados da aceitação integrada](verification.md#lote-10--aceitação-do-conjunto-completo)

A validação SQL verifica coerência dos movimentos financeiros, cobertura e presença dos cenários diretamente no banco. Os testes de integração verificam repetição, mudança de semente, recusa de substituição implícita, rollback e migrations adulteradas. Consulte [evidências](verification.md) para o que foi executado nesta reconstrução.

Referências de implementação: [COPY no PostgreSQL 17](https://www.postgresql.org/docs/17/sql-copy.html), [inicialização e healthchecks no Compose](https://docs.docker.com/compose/how-tos/startup-order/).

## Aceitação dos desafios de comércio v3

O gerador distribui cada grupo de cem pedidos pelos doze meses e sorteia o instante dentro do mês. A frequência representa demanda recorrente de uma pequena carteira, demanda regular em 20% do cadastro e compras esparsas no restante da população compradora. Os últimos 10% do cadastro permanecem sem pedidos. O 1% imediatamente anterior pode abrir pedidos que acabam cancelados. Reserve uma compra reembolsável na última semana de dezembro ao revisar o calendário.

A validação da v3 exige a participação mensal exata publicada no dicionário, a ordem das médias de compras dos três grupos, cobertura dos dois casos de inatividade e pelo menos um comprador com mais de 50 compras concluídas. Os números de pedidos por perfil são múltiplos de cem. As cargas anteriores mantêm a versão e o fingerprint originais até uma substituição explícita. A validação aplica a essas cargas os critérios financeiros e estruturais do lote 1.

Execute `python3 tests/commerce_acceptance.py` em um ambiente com Docker para conferir os pré-requisitos abaixo. A suíte carrega `small` nas sementes 2026 e 2027, mede também `medium` e `large` na semente 2026 e verifica a população de C14 em `large`. O catálogo informa modalidade e perfil mínimo de cada ID.

| IDs | População e casos de aceitação | Critério para avaliar a entrega |
|---|---|---|
| C01–C03 | Cadastro com as 15 combinações de região e aquisição, vendas nos três canais e clientes nos dois estados de inatividade | Conferir denominador cadastral, 36 combinações de mês e canal, exclusividade dos grupos de inativos |
| C04–C06 | Cinco regiões com entregas dentro e fora do prazo, itens com valores históricos, capturas divididas, tentativas falhas e estornos múltiplos | Atraso estrito, margem por competência e conciliação ao centavo por pedido. Zero divergências em C06 é válido |
| C07–C08 | Clientes com e sem retorno em 30 dias por canal, várias coortes com seguimento | Janela integral da recompra, tratamento de simultaneidade, tamanho de coorte fixo e censura em dezembro |
| C09–C10 | Receitas positivas heterogêneas, estornos pagos depois do mês da venda e em janeiro de 2025 | Corte mínimo de 80% com desempate por cliente. O caixa e a competência coincidem no horizonte completo e podem diferir por mês |
| C11–C13 | Tickets distintos por canal, pelo menos três frequências entre compradores recorrentes e entregas com ambos os desfechos por canal | Percentis contínuos com interpolação linear, dispersão amostral, unidade por cliente em C12 e por entrega em C13. Avaliar a justificativa e a sensibilidade do método escolhido |
| C14 | Em large, cadastro sem compras, pelo menos duas extensões de histórico entre 1 e 49 e uma acima de 50 | Conferir cardinalidade, desempate, equivalência ordenada, cinco medições aquecidas e espaço adicional para cada proposta |
| C15–C17 | Compradores nos dois semestres com permanência e troca, tentativas falhas com ambos os desfechos e regiões com categorias concorrentes | Uma transição por cliente, uma exposição por pedido e participações de categoria sobre o total regional |
| C18–C21 | Doze meses completos, compradores com intervalos repetidos e pelo menos cem compradores com receita positiva | Referência pré-novembro, ponderação por intervalo e cliente, cortes de exposição aninhados e previsão avaliada sem dados futuros |
| C22–C23 | Três canais com recompra e ausência de retorno na janela de 90 dias, histórico de estornos anteriores ao fechamento e créditos de dezembro pagos no ano seguinte | Evidência proporcional ao público, hipótese verificável para o piloto e confronto da reserva com desembolsos posteriores ao fechamento |

Quantidades, IDs e datas exigem correspondência exata. Para moeda e percentuais apresentados com duas casas, compare após o arredondamento final à precisão pedida. Para medidas de associação, intervalos e previsões de método aberto, confira a população, a reprodutibilidade dos cálculos e a coerência da interpretação com o método declarado.

## Aceitação dos desafios de telemetria v3

A migration `002_ingestion_batches.sql` acrescenta a trilha de ingestão com vínculo opcional para o bruto legado. `migrate --domain telemetry` preserva as recepções anteriores, seus índices e o manifesto. A v3 entra em vigor com uma carga nova ou com a substituição explícita de telemetria.

Cada lote cobre um dia UTC pela data de recepção. O calendário de lotes se estende até o dia que contém o último instante possível de recepção da escala. A chamada SQL `telemetry.reprocess_batch(lote)` aceita o identificador de um lote fechado e retorna a quantidade de recepções inscritas no reprocessamento pela primeira vez. Uma repetição do mesmo lote completo retorna zero e mantém as datas já registradas. Pedidos concorrentes para o mesmo lote são serializados. Lotes inexistentes ou ainda abertos geram erro. Use um banco descartável ao experimentar a operação, que modifica o estado de reprocessamento.

A validação reconstrói a grade de 15 minutos e verifica os identificadores de recepção, códigos, janelas e ausências. O número sintético de evento começa em 1 e percorre todos os sensores em cada posição. Uma posição é deliberadamente perdida nos múltiplos de 41, nas quatro primeiras posições de S0001, nas quatro últimas de S0002 e nas posições 192 a 215 de S0003, com contagem iniciada em zero. Eventos restantes têm conflito nos múltiplos de 53 e retransmissão nos múltiplos de 37 quando não há conflito. S0004 tem também uma retransmissão às 00:02 UTC para uma recepção inicial às 23:59 UTC. Os múltiplos de 47 têm atraso base de 6 a 18 horas. As recepções ordinárias têm atraso base entre 5 minutos e 25, 45, 65 ou 85 minutos, conforme a instalação.

Na recepção de menor identificador, a temperatura fica ausente nos múltiplos de 67 e fisicamente inválida nos múltiplos de 59 quando presente. Para a bateria, as frequências são múltiplos de 73 e 71, respectivamente. Uma retransmissão conserva esses campos. Nos conflitos, a temperatura da outra recepção difere.

Execute `python3 tests/telemetry_acceptance.py` para conferir as sementes 2026 e 2027 em `small` e 2026 em `medium` e `large`. Os testes incluem um caso de controle de seleção canônica, duas chamadas concorrentes de reprocessamento, checksums do bruto e alterações controladas. Os testes e a tabela abaixo avaliam os pré-requisitos do catálogo.

| IDs | População e casos de aceitação | Critério para avaliar a entrega |
|---|---|---|
| T01–T03 | Quatro instalações, códigos desconhecidos, atrasos nos dois lados de 60 minutos, valores ausentes e inválidos, recepções excedentes | Recepção em UTC com bruto completo, denominadores explícitos e união de problemas sem dupla contagem |
| T04–T06 | Grade integral, perdas isoladas, interrupções nas bordas e no interior, exposição nos dois lados da faixa | Cobertura por posição após escolha canônica e validação, limites operacionais inclusivos, duração pelo fim exclusivo |
| T07–T09 | Amostras diárias com pelo menos dez observações e tamanhos distintos, excursões físicas com referência suficiente | Dispersão amostral, referência anterior de 24 horas e distinção entre ponderação por evento e por sensor |
| T10 | Na escala large, janela histórica com dados elegíveis nas três durações | Equivalência dos resultados em cada janela, cinco tempos aquecidos, planos e bytes de índice |
| T11–T12 | Evento recebido em dois lotes, retransmissão idêntica, conflito com empate ou com chegada invertida e canônica inválida com alternativa válida | Rastrear toda recepção, respeitar a ordem canônica e reconhecer mudanças de valor envolvendo ausência |
| T13–T14 | Sete dias completos. Temperatura média das 15h e 16h entre 12 °C e 20 °C acima das 03h e 04h em cada instalação. Presença de eventos nos dois prazos e depois deles | Ciclo e dispersão com unidades, acompanhamento da mesma grade esperada e ganho de cobertura por prazo |
| T15–T16 | Três dias do mesmo sensor com pelo menos 82 das 96 posições válidas e intervalos de retenção com pelo menos 18 observações. Conflitos com efeito em validade e temperatura | Erro em °C sobre caso de controle, separação de ajuste e avaliação, mesma ordem de seleção e validação em cada política |
| T17–T19 | Quatorze dias completos com exposição variável em medium, interrupção com vizinhos ativos, lote fechado ainda sem reprocessar | Incerteza que considere o dia, cronologia que sustente o diagnóstico e comparação verificável dos estados antes e depois do reprocessamento |

Confira IDs, cardinalidades, ordenação de empates e datas de forma exata. Compare temperaturas e percentuais na precisão final do enunciado. Para métodos abertos, confira a reprodutibilidade, os dados de referência e a coerência da interpretação com o método declarado.

## Aceitação dos desafios de finanças e economia

A primeira carga de `finance` cria seu próprio schema e manifesto. Use `python3 lab.py up --domain finance` para acrescentá-la a uma base com outros domínios instalados, inclusive quando usarem outro perfil ou semente. Os perfis aumentam o número de carteiras e contratos e mantêm o calendário de 36 meses.

O contrato 1 percorre a passagem para o regime de pressão e tem parcelas inicial e final curtas. O contrato 3 fixa um caso prefixado que atravessa 29 de fevereiro de 2024. As condições desses dois contratos são fixas. Os demais variam desembolsos, cupons e mês de originação com a semente. A composição das carteiras, as três datas de início de regime, o mês de deflação e os prazos disponíveis são controlados. O sinal esperado da inflação é positivo em 34 observações e negativo em uma, com média maior no regime de pressão. Os valores por mês obedecem às faixas do dicionário. Os dados são completos dentro do modelo.

Execute `python3 tests/finance_acceptance.py` para verificar as populações abaixo em `small` com as sementes 2026 e 2027 e em `medium` e `large` com a semente 2026. O verificador de população retorna somente IDs sem os pré-requisitos. A suíte também confere casos de controle e alterações pontuais em um volume descartável.

| IDs | População e casos de aceitação | Critério para avaliar a entrega |
|---|---|---|
| F01–F04 | Seis combinações de mandato e tipo, doze meses de caixa, fim de fevereiro nos dois anos por tipo, três regimes e um mês de deflação | Conferir denominadores, sinais do caixa e corte mensal. Contar 29 e 28 dias no F03, respeitar limites das vigências e excluir o mês-base dos extremos |
| F05–F07 | Contratos que encerram em janeiro e outros com saldo posterior, quatro combinações de pontas por tipo e contratos corrigidos presentes em janeiro e fevereiro de 2026 | Conciliar o saldo de dezembro, a amortização de janeiro e o saldo seguinte. Separar primeira e última parcelas e manter o mesmo grupo na comparação durante a deflação |
| F08–F09 | Originações por regime, mandato e tipo. Todas as carteiras recebem em múltiplos meses em 2025 | Normalizar por meses de vigência no recorte. Para o mês de pico, conferir o desempate cronológico e o denominador anual |
| F10–F12 | Direitos futuros dos dois tipos em julho, movimentos positivos e negativos por ano e mandato, trajetórias de caixa com déficit e recuperação | Tratar o corte de datas, descontar pelas vigências, deflacionar cada movimento em sua data e acumular valores líquidos por dia antes de medir o déficit |
| F13–F15 | Fluxos futuros em todos os mandatos, contratos encerrados nos três prazos e nos dois tipos, pagamentos corrigidos com origens antes e depois da mudança simulada | Manter os mesmos fluxos no choque de desconto, conferir o resíduo da taxa implícita com tolerância de um centavo e aplicar o índice simulado às duas datas aplicáveis |
| F16–F18 | Três prazos com e sem pontas incompletas, múltiplas carteiras históricas por mandato e seis meses completos em cada janela de previsão | Ponderar tempos pela amortização na unidade de origem, comparar séries em escala compatível e impedir o uso das realizações posteriores a 2025 durante a previsão |
| F19–F21 | Carteiras dos três mandatos com originações em 2024, parcelas curtas e regulares e vários vencimentos futuros em janeiro de 2025 | Conferir a referência de poder de compra e o desempate. No cenário de juros simples, preservar correção e arredondamento por parcela. No F21, exigir equivalência antes da apresentação, com tolerância de R$ 0,01 por mandato |
| F22–F23 | Originações nos três regimes e carteira com os dois tipos e período curto em dezembro | Separar taxas e unidades, exigir evidências rastreáveis e aceitar interpretações distintas que respeitem os cortes e as regras contratuais |

Datas, contagens e saldos de origem exigem igualdade. Compare valores monetários com duas casas após o arredondamento indicado no enunciado e use as tolerâncias explícitas para medidas calculadas antes da apresentação. Nas entregas abertas, confira reprodutibilidade, coerência das premissas e evidências que sustentem as conclusões.

## Aceitação dos desafios de meteorologia

`python3 lab.py up --domain weather` cria o schema e o manifesto de meteorologia. Os perfis aumentam de 4 para 16 e 96 estações e mantêm os mesmos 1.096 dias, com 13.152 posições previstas por estação. A semente muda os fatos, incluindo a intensidade do calor observado e a chuva. A geografia, o calendário e a agenda de defeitos são fixos.

O máximo médio diário ocorre às 14h e o mínimo, às 06h, por estação e ano local. A diferença esperada é de 5 a 12 °C. Janeiro e fevereiro têm média de 4 a 14 °C acima de junho e julho. A correlação entre temperatura e umidade deve ficar abaixo de −0,5 em cada estação e ano. A umidade média dos intervalos chuvosos fica de 8 a 30 pontos percentuais acima da dos intervalos secos na verificação conjunta.

Entre 10 e 16 de fevereiro de 2025, o interior e o planalto têm picos vespertinos médios acima das mesmas datas de 2023 e 2024. O aumento aceito é de 6 a 13 °C no interior e de 5 a 12 °C no planalto, com máximas vespertinas diárias de pelo menos 37 e 33 °C, respectivamente. Litoral e serra têm diferença absoluta de até 4 °C. A estação 2 contém uma falha de temperatura às 02h locais em 12 de fevereiro e também medições válidas durante o calor. As lacunas de linha, os acumulados ausentes e os erros de temperatura se repetem a cada 41, 37 e 47 dias, respectivamente, com fase por estação. Isso produz cerca de 27 posições ausentes, 30 acumulados ausentes e 23 temperaturas inválidas por estação no horizonte, além da falha de controle.

Execute `python3 tests/weather_acceptance.py` para conferir os sinais, as mutações controladas e as populações em `small` com sementes 2026 e 2027 e em `medium` e `large` com a semente 2026. A suíte usa um volume descartável. O verificador de população devolve apenas IDs cujos pré-requisitos falharem.

| IDs | População e casos de aceitação | Critério para avaliar a entrega |
|---|---|---|
| M01–M02 | Quatro ambientes e estações em diferentes altitudes. Fevereiro inclui 29 dias, posições sem observação e flags parciais | Conferir extremos e empates, usar 348 posições esperadas por estação e contar a disponibilidade por variável |
| M03–M04 | Dias elegíveis secos e chuvosos por estação em janeiro. Pelo menos três dias completos de temperatura em junho | Exigir cobertura da variável aplicável, usar dia local e respeitar o primeiro dia nos empates |
| M05–M06 | Três anos com períodos quente e frio e sete dias consecutivos de calor no interior | Dar pesos iguais conforme a unidade de análise. Conferir duração, datas e limiar térmico antes de arredondar |
| M07–M08 | Pares com as quatro combinações de chuva. Várias janelas completas por mês e estação costeira | Usar o mesmo dia nos pares, excluir dias sem cobertura e respeitar os limites do mês ao acumular |
| M09–M10 | Planalto e serra com desnível positivo e horários pareados. Transições para chuva e permanência em seco nos quatro ambientes | Conferir sinal por 100 m, unidade e denominador. Exigir adjacência temporal na transição |
| M11–M12 | Doze horários por estação, ano e período em 2023 e 2024. Horários com observações secas e chuvosas e variação nas duas medidas | Tornar horários e tamanhos de amostra legíveis e explicitar os filtros de qualidade e de pareamento |
| M13–M14 | Pares de estações em janelas fria e quente com ocorrência discordante. Fevereiro completo nos três anos, com calendário bissexto | Preservar os pares, declarar o nível de incerteza, separar histórico de avaliação e explicar o tratamento do dia bissexto |
| M15–M16 | Casos secos e chuvosos às 08h, 10h e 12h, com pelo menos uma estação vizinha observada no mesmo horário. Dias completos e mudanças na classificação por cadência | Manter os valores ocultos fora do ajuste e reportar os erros por classe. Reusar os mesmos dias ao comparar as cadências |
| M17–M18 | Episódio regional com estações de referência e falha individual. Fevereiro com lacunas e falhas parciais | Rastrear evidências no calendário local, explicar a diferença entre fenômeno e falha e justificar a decisão por variável |

Compare datas, contagens e flags exatamente. Use uma casa decimal para as temperaturas, precipitações, umidades e percentuais salvo precisão indicada no enunciado. Nas entregas abertas, confira reprodutibilidade, critérios de inclusão e compatibilidade entre conclusões e evidências.

## Aceitação dos desafios de oceanografia

Execute `python3 tests/ocean_acceptance.py` em um ambiente com Docker Compose. A suíte cria um volume descartável e exercita as sementes 2026 e 2027 em `small` e a semente 2026 em `medium` e `large`. Cada perfil preserva oito ciclos completos de 12 horas. A semente determina a fase e as amplitudes do transecto. A malha de pontos e o calendário permanecem fixos.

Na boca, o vetor gira no sentido horário com intensidade constante em cada camada. A seção se torna mais alongada no canal e no interior. O nível de cada ponto cruza o zero em descida 30 minutos depois da boca no canal e 70 minutos depois da boca no interior. Nessa passagem, a corrente de 2 m aponta para leste. A série de 8 m atrasa dez minutos e tem 65% da intensidade da série de 2 m após o alinhamento. Cada posição tem 2.880 amostras de nível e 5.760 de corrente.

| IDs | População e casos | Critério de avaliação |
|---|---|---|
| O01–O03 | Três locais e duas camadas. Dias completos com extremos e quatro setores de rumo | Conferir a grade, os empates na precisão publicada e o fechamento em 1.440 minutos por dia |
| O04–O05 | Boca e interior simultâneos, desníveis dos dois sinais e passagens ascendentes e descendentes | Conservar o sinal e os empates. Parear apenas instantes do mesmo transecto e classificar a passagem com amostra posterior |
| O06–O07 | Velocidades dos dois lados de 0,68 m/s no canal. Travessias consecutivas do norte nas duas camadas da boca | Respeitar bordas e fim exclusivo. Avaliar sinal e magnitude do giro no arco curto |
| O08–O09 | Camadas simultâneas com rumos distintos. Folgas acima e abaixo do limite no interior | Conferir afastamento, horário e intensidade no mesmo instante. Usar referência vertical e calado compatíveis |
| O10–O11 | Ciclos completos em ambas as metades da campanha. Boca circular e correntes com alongamento nos outros pontos | Separar ajuste e avaliação. Conferir atrasos em minutos, orientação e escalas iguais nos eixos |
| O12–O13 | Dois turnos de 180 intervalos e três coletas de quatro amostras no segundo dia | Distinguir deslocamento líquido de percurso, converter segundos em metros e comparar as coletas com o mesmo dia de referência |
| O14–O15 | Três dias de ajuste e um de avaliação. Rumos variáveis e sinal em duas camadas | Explicitar a regra para platôs, avaliar horários e alturas. Conferir o alinhamento e os resíduos das correntes no dia reservado |
| O16–O17 | Três pontos com giro completo e diferentes variações de intensidade. Janela conjunta viável no interior | Comparar os locais com a mesma duração. Conferir ambos os limites operacionais a cada intervalo da janela proposta |

Compare horários da grade, contagens e durações exatamente. Para valores derivados dos vetores arredondados, aceite até 0,0002 m/s por componente. Para os extremos de nível, use a resolução publicada de 0,001 m. As entregas abertas exigem uma janela reproduzível, convenções explícitas e evidência para a decisão.

## Aceitação dos desafios de logística

`python3 tests/logistics_acceptance.py` cria um projeto Compose descartável. A suíte confere as sementes 2026 e 2027 em `small` e 2026 nos perfis maiores. Cada rede repete a mesma oferta durante 28 dias. A semente muda volumes individuais, minutos de liberação e duração das viagens. Nas quintas e sextas chegam ao hub 24 paletes para o serviço das 09h. Doze aguardam até as 14h e duas expedições perdem o prazo. Nos outros dias chegam de 8 a 10 paletes ao hub, todos atendidos pela manhã. Uma carga por dia usa o entreposto alternativo.

`python3 lab.py migrate --domain logistics` converte uma carga existente em alocações carga–etapa–viagem. A migration compara todos os campos da linha do tempo reconstruída com os eventos anteriores e reverte a transação se houver divergência. A versão do gerador passa a 2 para cargas da versão oficial anterior, preservando semente, perfil e horário de carga. A linha do tempo permanece consultável em `logistics.events`. Consultas de ocupação e itinerário podem partir das [alocações](data-dictionary.md#logística-e-operações).

| IDs | Pré-requisitos | Avaliação |
|---|---|---|
| L01–L03 | Dois corredores com distâncias distintas, duas promessas, dias de pico e uma partida vazia no primeiro dia | Conferir sentido dos trechos, empates, contagem de cargas e volume em paletes. Incluir capacidade disponível nas viagens sem embarque |
| L04–L06 | Entregas pontuais e atrasadas, fila presente e ausente e, às 08h30, cargas em trânsito e em transferência | Incluir todas as cargas no denominador semanal. Aplicar os cortes aos eventos na ordem temporal e reconciliar o inventário com a liberação |
| L07–L08 | Tempos positivos em cada fase, tráfego nos dois corredores e veículos circulando vazios | Reconciliar os minutos com o tempo entre liberação e entrega. Contar o percurso do veículo uma vez por viagem e o percurso do palete em cada trecho |
| L09–L11 | Quatro semanas completas, margens de conexão dos dois lados do choque e cargas urgentes preteridas em todos os picos | Usar dias como denominador em L09. Aceitar conexão no limite dos 20 minutos. Distinguir número de pares do volume de cargas únicas |
| L12–L13 | Dois atrasos recuperáveis na primeira quinta e sexta. Rotas de custos distintos e oferta insuficiente para concentrar todo o volume no corredor mais curto | Validar a alocação completa com prazos obrigatórios. No L12 conferir as primeiras viagens originais. No L13 conferir o custo por trecho e um limite inferior que sustente o ótimo |
| L14–L15 | Três semanas anteriores ao corte e uma semana reservada. A demanda do hub ora cabe nas 12 vagas, ora as excede | Conferir blocos inteiros não negativos, atendimento da maior demanda de treinamento para cada dia da semana e necessidade do último bloco. Avaliar os sete dias reservados e reproduzir a referência de erro sem usar o futuro |
| L16 | Viagens alternativas e ao menos duas alocações pontuais com horários de entrega diferentes em 11 de janeiro | Validar ambas as propostas, comprovar o custo mínimo da primeira e conferir as diferenças por carga. Exigir antecipação por mudança de corredor |
| L17–L18 | Oito dias com fila residual na rede 1 e um despacho pontual viável no segundo plantão de sexta | Conferir a frequência contra os 28 dias, confrontar horários de oferta e demanda e reconciliar vagas livres, folgas e empates da alocação entregue |

Para conferir uma proposta de despacho, prepare um vetor JSON com um objeto por carga e os campos inteiros `shipment_id`, `first_trip` e `second_trip`. Passe o vetor à função `logistics.plan_violations(origem, dia, proposta, exigir_pontualidade)`. A função lê a proposta e devolve uma linha por violação, com o motivo e o identificador da carga, viagem ou origem. Uma proposta válida para aquele escopo devolve zero linhas. Por exemplo, a consulta abaixo exercita a detecção de cargas ausentes.

```sql
SELECT * FROM logistics.plan_violations(1, DATE '2024-01-04', '[]'::jsonb, true);
```

Confira separadamente as restrições específicas e o objetivo de cada desafio. Para o L14, confronte os blocos propostos com as 12 vagas existentes e a demanda observada por dia. O último bloco contratado precisa cobrir pelo menos um palete de um dia de treinamento. Contagens, minutos inteiros, volumes e palete-quilômetros pedem igualdade exata. Compare percentuais e médias após arredondar à precisão apresentada. Avalie os pareceres pela rastreabilidade das evidências e das decisões.

## Aceitação dos desafios de infraestrutura

Execute `python3 tests/infra_acceptance.py`. A suíte cria um projeto Compose descartável. Os perfis têm 2, 16 e 128 hosts divididos igualmente entre duas zonas. A semente varia a demanda de cada réplica e, por consequência, os recursos e a latência. O calendário de incidentes e a cobertura das sondas são fixos para permitir comparação entre sementes.

No meio-dia UTC de cada dia a API recebe um pico de uma hora. A demanda média nesse pico supera o dobro da maior taxa nas janelas de uma hora imediatamente anterior e posterior. A CPU chega à reserva e a menor latência no pico supera o triplo do máximo nessas referências. O serviço de lançamentos perde dois intervalos consecutivos às 03h da quinta-feira e retoma no intervalo das 03h30. O coletor perde um intervalo por réplica na terça às 02h15. As duas fontes sustentam diagnósticos diferentes nesses horários.

| IDs | Pré-requisitos da investigação | Critério de avaliação |
|---|---|---|
| I01–I02 | Duas zonas, encaixe exato de CPU e memória, primeiro turno completo | Conferir as duas restrições simultâneas e converter a taxa em volume antes de totalizar o turno |
| I03–I04 | Semana completa de sondas, interrupção contínua e lacuna com sonda positiva | Reconciliar o denominador em minutos-réplica. Conferir o instante de retomada e respeitar o fim exclusivo |
| I05–I06 | Hosts com duas réplicas simultâneas, um dia incompleto de coleta e episódios com perdas parciais e totais | Comparar consumo simultâneo com capacidade instalada e aplicar o primeiro desempate temporal. Reconciliar volumes por episódio e tipo |
| I07–I08 | Janelas adjacentes completas e taxas de atendimento distintas entre os intervalos do quarto dia | Exigir as três janelas por episódio e conferir o retorno em cada métrica. Ponderar latência pelo volume atendido na medida por requisição |
| I09–I11 | Interrupção simultânea nas duas zonas, reserva ociosa durante saturação e violações distintas dos dois compromissos | Avaliar coincidência em tempo de relógio, preservar unidades de CPU-tempo e separar denominadores de disponibilidade e de latência |
| I12–I13 | Seis dias anteriores e um reservado. Há demanda e latência em dois regimes por réplica da API em ambos os períodos | Conferir o corte de treino, o tratamento da lacuna e a referência do sexto dia. Aceitar limiares distintos dentro do intervalo sustentado pelos dados. Exigir contagens de erros no período reservado |
| I14–I15 | Quatro fases com 24 observações cada por réplica da API no primeiro dia. Seis pares no horário da lacuna por réplica | Reconciliar estimativas e referência nas mesmas horas civis. Preservar o total já observado e aplicar a faixa assumida apenas à parcela perdida |
| I16–I17 | Há três estados distinguíveis e o pico por host cabe após ampliação da reserva | Verificar janela, unidade e origem das evidências do parecer. Conferir viabilidade, minimalidade por host, respeito às outras reservas e hipótese de custo constante |

Volumes e horários pedem igualdade exata. Aceite diferenças de até 0,01 na última unidade apresentada das medidas arredondadas a duas casas. Nos trabalhos de previsão e nos pareceres, avalie se outra pessoa consegue reproduzir o recorte e verificar a conclusão.

## Aceitação dos desafios de benchmark

Execute `python3 tests/benchmark_acceptance.py` para verificar a carga isolada, a troca de sementes, a reprodução, as alterações controladas, os pré-requisitos dos desafios e a equivalência do workload v1. A suíte usa um projeto Compose descartável. Passe `--reports workspace/benchmark/aceitacao` para guardar os três JSONs de medição. [Protocolo de medição](benchmark.md) · [Pré-requisitos em SQL](../tests/benchmark_population.sql)

| IDs | Pré-requisitos da investigação | Critério de avaliação |
|---|---|---|
| B01–B02 | Uma conta inativa e quatro frequências distintas entre as ativas | Reconciliar contagens e bytes. Exigir cadastro completo em B01 e participação calculada com denominadores do universo em B02 |
| B03–B04 | Empates no conjunto de 25 eventos e falhas nos dois lados da meia hora | Conferir os dois critérios de ordenação no limite de B03. Cobrir o fim exclusivo e conferir cada falha em B04 |
| B05–B06 | Janelas com seletividades distintas e contas presentes em ambos os plantões | Separar seletividade de linhas efetivamente visitadas. Em B06, garantir uma linha por conta e igualdade dos conjuntos ordenados |
| B07–B09 | Dia completo e meia-noite seguinte em `medium`. Contas com frequências distintas em `small` | Conferir máximos a partir das falhas, população e fronteira UTC. Em B08 comparar o mesmo contrato com os dois parâmetros |
| B10–B11 | Janelas curtas com falhas e uma hora completa em `small` | Distinguir medições isoladas e combinadas em B10. Verificar repetições, dispersão e magnitude do efeito em B11 |
| B12–B13 | Janelas de até um dia em `medium`. Contas 3 e 6 elegíveis na primeira hora nas duas sementes | Conferir a seletividade de cada largura. Em B13, comparar estimativa e observação no mesmo nó e considerar seus loops |
| B14–B15 | Dia completo com falhas e respostas em `medium`. Histórico da conta 3 e falhas em intervalos curtos em `small` | Conferir pesos, unidades e variação das amostras em B14. Em B15, rastrear o orçamento em bytes, as duas consultas e a justificativa da decisão |

Contagens, bytes, chaves, valores e ordem exigida pedem igualdade exata entre configurações. Avalie desempenho com a distribuição da própria execução, planos e armazenamento adicional. Os tempos variam conforme máquina e condições de execução.
