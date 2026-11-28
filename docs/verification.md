# Verificação da reconstrução

As evidências da revisão de modelagem de 28/11/2026 ficam no [registro de normalização relacional](normalizacao-relacional.md).

Executada em 2026-11-26 com Python 3.14.4, Docker 29.9.2, Compose 5.6.1 e a imagem `postgres:17-bookworm` disponível no ambiente.

| Verificação | Resultado |
|---|---|
| Testes unitários dos geradores | 3 testes aprovados |
| Banco novo e repetição de `up` | Mesmo conteúdo em todas as tabelas e mesmo manifesto |
| Troca de semente sem autorização de substituição | Recusada, dados preservados |
| Troca explícita e retorno à semente original | Conteúdo original reproduzido |
| Falha de restrição durante uma substituição | Transação revertida, dados anteriores preservados |
| Checksum de migration divergente | Aplicação recusada |
| Erro no meio de uma migration | Lote revertido, tabela intermediária ausente |
| Inconsistência financeira inserida no banco de teste | Validação independente falhou como esperado |
| Escala medium | Carga e validação aprovadas |
| Escala large | Carga e validação aprovadas: 300.000 pedidos, 750.265 itens e 1.202.373 mensagens brutas |

A escala grande expôs duas consultas lentas na validação. Elas foram ajustadas para conferir os conjuntos completos sem privilegiar a procura da primeira divergência; a validação completa passou em aproximadamente três segundos neste ambiente. Isso não é uma meta portátil de desempenho.

O banco de uso diário foi deixado em `small`, semente `2026`. Os bancos temporários de integração foram removidos. Nenhum gabarito foi carregado ou publicado. As respostas dos 24 desafios não foram resolvidas nem verificadas nesta reconstrução; os testes cobrem a infraestrutura e os dados.

O ponto de partida foi o commit `738e65551289d44fac9e9a5138a4d9ea48413290` de `Victor-TelesF/sql-lab`. A cópia original no WSL tinha alterações não commitadas e permaneceu intacta. A reconstrução foi feita em outra cópia, na branch `rebuild/investigative-postgres`, mantendo o histórico como ancestral.

## Lote 1 · Autonomia da carga (2026-11-27)

Em PostgreSQL 17.12, os quatro testes unitários e a suíte `python3 tests/integration.py` passaram. Cada domínio foi instalado e validado sozinho em um banco vazio. Com ambos instalados, a troca da semente de comércio alterou os pedidos e preservou o conteúdo, o manifesto e a data de carga de telemetria. A troca de semente de telemetria também alterou as leituras. O retorno à semente original reproduziu os dados.

Duas sessões pediram a mesma carga de comércio. O teste observou a segunda sessão em espera no bloqueio do PostgreSQL e contou uma única execução da geração. A repetição com os dois domínios instalados também passou com o gerador configurado para acusar qualquer chamada. Uma falha de restrição no segundo domínio de uma substituição conjunta reverteu os dados e os manifestos dos dois. Uma coluna local com valor padrão em produtos continuou compatível com o `COPY` de colunas explícitas.

Em uma verificação adicional, a revisão `01aa79ee4a04` gerou uma base `small` com semente 2026 e um índice de estudo. Um dump dessa base foi restaurado em outro projeto Compose. A migração preservou as contagens e os checksums de conteúdo das oito tabelas, a definição do índice, as versões e datas das migrations de domínio e a data original da carga. O primeiro `up` após a conversão reconheceu os dois manifestos e validou o conjunto. A suíte também confirmou que um manifesto legado desconhecido interrompe a migração e preserva o registro anterior.

Medição em um projeto descartável com os índices iniciais e semente 2026. O tempo de `seed` inclui a conferência das migrations, a geração, o `COPY` e o `ANALYZE`. O serviço já estava iniciado.

| Perfil | Linhas de comércio | Linhas de telemetria | Bytes das oito tabelas com índices | Tempo de `seed` | Tempo de `validate` |
|---|---:|---:|---:|---:|---:|
| small | 6.110 | 9.631 | 2.498.560 | 0,54 s | 0,21 s |
| medium | 147.424 | 120.286 | 30.285.824 | 3,38 s | 0,46 s |

Os bytes correspondem à soma de `pg_total_relation_size` das tabelas de negócio após a carga. Os tempos representam uma execução local por perfil. A medição de pico de WAL e temporários e uma nova execução de `large` ficaram fora desta rodada.

## Lote 2 · Comércio e clientes (2026-11-27)

Em PostgreSQL 17.12, passaram os quatro testes unitários, a integração do laboratório e a aceitação específica de comércio v3. As execuções usaram projetos Compose descartáveis. Na carga `small`, as sementes 2026 e 2027 produziram as participações mensais previstas para os doze meses. Em ambas, o primeiro trimestre representou 18% dos pedidos e o terceiro, 24%. Novembro concentrou 16%, seguido de dezembro com 12%. Os três grupos de compradores apresentaram as médias de frequência na ordem esperada.

A integração confirmou reprodução de conteúdo, substituição isolada e rollback. Em uma base adicional, a CLI original da revisão `01aa79e` criou os dados e o manifesto global. A CLI atual migrou e validou essa base, preservou os checksums de conteúdo dos dois domínios e identificou comércio como v2. O primeiro pedido de carga v3 exigiu substituição explícita. A substituição de comércio alterou os pedidos e preservou conteúdo, manifesto e data de carga de telemetria.

Um caso de controle com dois itens e dois estornos conferiu, ao centavo, as parcelas de caixa e competência nos dois lados da virada do ano. Em alterações controladas, o verificador rejeitou uma captura aumentada em R$ 1, um pedido deslocado de fevereiro para janeiro, a concentração de todos os pedidos em um único cliente e a antecipação para dezembro de todos os estornos de janeiro.

O catálogo tem 23 IDs de comércio com links conferidos, sendo 15 só SQL, seis híbridos e dois livres. A aceitação conferiu os pré-requisitos das investigações no perfil mínimo. No C14, a carga `large` apresentou de zero a 110 compras concluídas por cliente e 46 contagens distintas entre 1 e 49. Essa evidência cobre o caso de truncamento, o retorno parcial e o vazio. A medição de latência após a criação de índices faz parte da investigação do aluno.

### Medições do domínio de comércio

Uma execução por combinação, com os índices iniciais. Os tempos abrangem a carga pela CLI (verificação de migrations, geração, envio por `COPY` e `ANALYZE`) e a validação SQL. Dados e índices são a soma de `pg_table_size` e `pg_indexes_size`, respectivamente, nas seis tabelas de comércio.

| Perfil | Semente | Linhas | Dados (bytes) | Índices (bytes) | Carga | Validação |
|---|---:|---:|---:|---:|---:|---:|
| small | 2026 | 6.110 | 696.320 | 262.144 | 0,43 s | 0,22 s |
| small | 2027 | 6.142 | 696.320 | 262.144 | 0,43 s | 0,23 s |
| medium | 2026 | 147.424 | 11.845.632 | 4.087.808 | 2,40 s | 0,42 s |
| large | 2026 | 1.455.733 | 112.050.176 | 39.600.128 | 26,00 s | 2,73 s |

| Tabela | small (2026) | medium (2026) | large (2026) |
|---|---:|---:|---:|
| Clientes | 300 | 3.000 | 12.000 |
| Produtos | 60 | 60 | 60 |
| Pedidos | 1.200 | 30.000 | 300.000 |
| Itens | 2.977 | 75.022 | 750.265 |
| Tentativas de pagamento | 1.431 | 35.787 | 357.867 |
| Estornos | 142 | 3.555 | 35.541 |

Em uma segunda execução com a semente 2026, o Docker informou 16.709.971.968 bytes de memória total disponível ao motor. Um projeto iniciado com volume vazio recebeu os três perfis em sequência. Durante a carga e a validação, medi o diretório de dados e seu subdiretório de WAL com `du -sk`. Os máximos abaixo são amostrais. O WAL já está incluído no diretório de dados. A última coluna mostra os bytes escritos em arquivos temporários desde a criação do banco, conforme `pg_stat_database.temp_bytes`. O pico instantâneo dos temporários individuais permanece sem medição.

| Perfil | Amostras | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária acumulada (bytes) |
|---|---:|---:|---:|---:|
| small | 4 | 48.092 | 16.396 | 0 |
| medium | 11 | 79.640 | 32.780 | 2.473.984 |
| large | 81 | 439.256 | 229.388 | 70.817.692 |

## Lote 3 · Engenharia e qualidade (2026-11-27)

Em PostgreSQL 17.12, passaram os quatro testes unitários, a integração do laboratório e a aceitação específica de telemetria v3. A integração conferiu a criação de telemetria isolada, a mudança de conteúdo entre sementes, a reprodução da original e a operação conjunta com comércio. A substituição isolada preservou o conteúdo e o manifesto do outro domínio. As execuções em PostgreSQL usaram projetos Compose descartáveis.

Uma carga real da revisão `01aa79e` foi criada em outro projeto descartável com um índice de estudo. A migration passou pela conversão do manifesto global, manteve telemetria na versão 2 com a data original e preservou o índice e os checksums dos sensores e das 9.619 recepções. As recepções antigas continuaram sem lote. A validação aceitou a versão anterior, e o primeiro pedido de carga v3 exigiu substituição explícita.

O caso de controle conferiu três decisões canônicas escolhidas manualmente. Uma recepção com identificador maior chegou primeiro. Duas recepções simultâneas exigiram o identificador como desempate. Uma recepção inválida permaneceu canônica mesmo com uma alternativa válida. Duas chamadas concorrentes ao mesmo lote produziram uma carga completa e uma repetição sem inserções, com os mesmos checksums do bruto e da população canônica. As chamadas com lote inexistente ou aberto foram recusadas. Em alterações controladas, o SQL rejeitou um empate alterado, a remoção das recepções de um sensor e a retirada de uma recepção do reprocessamento.

O catálogo preserva T01–T10 e acrescenta T11–T19. Os 19 IDs e links foram conferidos, com 12 desafios só SQL, cinco híbridos e dois livres. A aceitação selecionou amostras com a população necessária nos perfis mínimos. Nos sete primeiros dias, o contraste térmico entre as faixas das 15h–17h e das 03h–05h ficou entre 12 °C e 20 °C em cada instalação, nas duas sementes de `small`. As verificações cobrem a população e as regras dos dados. A resolução dos desafios e a comparação de índices do T10 ficam a cargo do aluno.

### Medições do domínio de telemetria

Uma execução por combinação, com os índices iniciais. Os tempos incluem carga pela CLI e validação SQL. Dados e índices correspondem à soma de `pg_table_size` e `pg_indexes_size` nas quatro tabelas. Outros testes descartáveis executaram em paralelo durante parte da medição.

| Perfil | Semente | Linhas | Dados (bytes) | Índices (bytes) | Carga | Validação |
|---|---:|---:|---:|---:|---:|---:|
| small | 2026 | 10.924 | 1.245.184 | 319.488 | 0,51 s | 0,25 s |
| small | 2027 | 10.923 | 1.245.184 | 319.488 | 0,47 s | 0,23 s |
| medium | 2026 | 127.006 | 12.025.856 | 2.916.352 | 1,98 s | 0,68 s |
| large | 2026 | 1.235.488 | 115.179.520 | 27.820.032 | 19,19 s | 5,78 s |

| Tabela | small (2026) | medium (2026) | large (2026) |
|---|---:|---:|---:|
| Sensores | 12 | 48 | 120 |
| Lotes de ingestão | 10 | 27 | 105 |
| Recepções brutas | 9.760 | 122.353 | 1.223.832 |
| Recepções reprocessadas | 1.142 | 4.578 | 11.431 |

Em outra execução com a semente 2026, um volume descartável recebeu os três perfis na sequência. O Docker informou 16.709.971.968 bytes de memória disponível ao motor. Medi o diretório de dados e o WAL com `du -sk` durante cada carga e validação. Os máximos são amostrais e o diretório de dados já inclui o WAL. A última coluna registra o volume acumulado de arquivos temporários escritos, conforme `pg_stat_database.temp_bytes`. O pico instantâneo dos temporários individuais ficou sem medição.

| Perfil | Amostras | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária acumulada (bytes) |
|---|---:|---:|---:|---:|
| small | 3 | 48.632 | 16.396 | 0 |
| medium | 9 | 105.724 | 32.780 | 37.049.728 |
| large | 54 | 711.500 | 213.004 | 438.447.232 |

## Lote 4 · Finanças e economia (2026-11-27)

Em PostgreSQL 17.12, passaram os quatro testes unitários, a integração e as suítes de aceitação de finanças, comércio e telemetria. A aceitação de `finance` instalou finanças em um banco vazio, verificou a repetição sem nova geração e confirmou que a troca de semente mudou o índice, os contratos e as parcelas. O retorno à semente original reproduziu as quatro tabelas. A substituição isolada preservou o conteúdo e o manifesto de comércio. A integração instalou finanças ao lado de comércio e telemetria existentes e conferiu conteúdo, manifestos e datas das cargas anteriores, inclusive em uma base com telemetria v2 e índice de estudo. A validação conjunta passou em `small` e `medium`.

Dois contratos de controle conferiram um período inicial de 15 dias, um período de 29 dias no ano bissexto, a mudança de regime em julho e a devolução total de R$ 1.900,03 de principal em unidades de origem. O desconto de dois recebimentos foi conferido antes do arredondamento em duas datas de avaliação. As avaliações em termos nominais e reais diferiram em menos de R$ 0,01 em cada data. O SQL rejeitou as cinco alterações controladas, envolvendo um centavo nos juros, um centavo no saldo, um dia no período de cobrança, uma unidade na oitava casa do índice e a remoção de uma parcela.

Foram conferidos 23 IDs e links, com 12 desafios só SQL, nove híbridos e dois livres. A aceitação confirmou os pré-requisitos de população de todos os enunciados em quatro combinações de perfil e semente. O teste verifica os dados disponíveis para a investigação. A resolução dos enunciados fica a cargo do aluno.

### Medições do domínio de finanças

Uma execução por combinação, com os índices iniciais. O tempo de carga inclui conferência das migrations, geração, `COPY` e `ANALYZE`. Dados e índices correspondem à soma de `pg_table_size` e `pg_indexes_size` nas quatro tabelas. A integração executou em paralelo durante parte da medição.

| Perfil | Semente | Linhas | Dados (bytes) | Índices (bytes) | Carga | Validação |
|---|---:|---:|---:|---:|---:|---:|
| small | 2026 | 2.508 | 393.216 | 114.688 | 0,41 s | 0,23 s |
| small | 2027 | 2.508 | 393.216 | 114.688 | 0,39 s | 0,22 s |
| medium | 2026 | 41.133 | 3.645.440 | 999.424 | 0,71 s | 0,52 s |
| large | 2026 | 411.033 | 31.809.536 | 9.428.992 | 4,45 s | 4,19 s |

| Tabela | small (2026) | medium (2026) | large (2026) |
|---|---:|---:|---:|
| Carteiras | 12 | 100 | 1.000 |
| Meses econômicos | 36 | 36 | 36 |
| Contratos | 240 | 4.000 | 40.000 |
| Parcelas | 2.220 | 36.997 | 369.997 |

Em outra execução, os três perfis de finanças com semente 2026 foram carregados sequencialmente num volume descartável. O Docker informou 16.709.971.968 bytes de memória disponível. Os máximos de espaço observados por `du -sk` são amostrais. O diretório de dados já inclui o WAL. O contador de escrita temporária do PostgreSQL permaneceu em zero nesta execução de carga e validação. A execução de todos os domínios na escala final e o orçamento de 40 GB serão aferidos no lote 10.

| Perfil | Amostras | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária acumulada (bytes) |
|---|---:|---:|---:|---:|
| small | 5 | 47.676 | 16.396 | 0 |
| medium | 7 | 52.184 | 16.396 | 0 |
| large | 31 | 157.528 | 81.932 | 0 |

## Lote 5 · Meteorologia (2026-11-27)

Em PostgreSQL 17.12, a suíte de aceitação instalou `weather` em um banco vazio, confirmou o reaproveitamento da carga na repetição e verificou que trocar a semente mudou as observações. Voltar à semente 2026 reproduziu as duas tabelas. As substituições preservaram os dados, o manifesto e a data de carga de comércio, instalado com a semente 2031.

Os quatro testes unitários, a integração e a aceitação de finanças também passaram. A integração validou os quatro domínios juntos em `small` e `medium` e preservou o conteúdo e os manifestos dos três domínios que já estavam carregados ao adicionar meteorologia à base legada.

O SQL conferiu os 1.096 dias locais em cada perfil, inclusive 29 de fevereiro de 2024, e as fronteiras UTC da grade. Os casos de controle distinguiram uma posição sem linha, um acumulado ausente e uma temperatura inválida. As constraints rejeitaram um horário fora da grade, umidade acima de 100%, temperatura válida fora da faixa e precipitação negativa. O validador rejeitou três alterações controladas nos dados aceitos pelas constraints. As alterações mascararam o erro de temperatura como leitura válida, removeram o sinal de calor de uma estação e excluíram uma posição que deveria existir no dia bissexto.

Os sinais diários e anuais, a dependência entre temperatura, umidade e chuva e o episódio regional passaram em todos os perfis aferidos. O catálogo de meteorologia tem 18 IDs e links verificados, com dez desafios só SQL, seis híbridos e dois livres. A suíte verificou os pré-requisitos de população dos 18 enunciados nas quatro combinações da tabela. Os enunciados permanecem abertos para resolução pelo aluno.

### Medições do domínio de meteorologia

Uma execução por combinação, com os índices iniciais. A carga inclui conferência das migrations, geração, `COPY` e `ANALYZE`. Dados e índices correspondem às somas de `pg_table_size` e `pg_indexes_size` nas duas tabelas. A última coluna mede a verificação dos pré-requisitos dos desafios, executada após a validação da carga.

| Perfil | Semente | Estações | Observações | Dados (bytes) | Índices (bytes) | Carga | Validação | População |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| small | 2027 | 4 | 52.500 | 3.760.128 | 1.703.936 | 0,84 s | 0,35 s | 0,33 s |
| small | 2026 | 4 | 52.500 | 3.760.128 | 1.703.936 | 0,75 s | 0,36 s | 0,33 s |
| medium | 2026 | 16 | 210.000 | 14.770.176 | 6.676.480 | 1,98 s | 0,67 s | 0,68 s |
| large | 2026 | 96 | 1.260.022 | 86.646.784 | 39.796.736 | 9,89 s | 3,44 s | 4,66 s |

O Docker informou 16.709.971.968 bytes de memória disponível. As medições abaixo foram feitas na mesma execução, após instalar comércio em `small`. As amostras de `du -sk` cobrem carga, validação e verificação de população. O diretório de dados já inclui WAL. A escrita temporária corresponde à diferença em `pg_stat_database.temp_bytes` por etapa medida. O orçamento do conjunto completo será aferido no lote 10.

| Perfil | Semente | Amostras | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária acumulada (bytes) |
|---|---:|---:|---:|---:|---:|
| small | 2027 | 6 | 75.368 | 32.780 | 6.991.256 |
| small | 2026 | 6 | 72.368 | 32.780 | 6.991.744 |
| medium | 2026 | 11 | 131.568 | 65.548 | 27.969.680 |
| large | 2026 | 55 | 517.364 | 213.004 | 234.912.604 |

## Lote 6 · Oceanografia (2026-11-27)

A suíte instalou `ocean` sozinho em PostgreSQL 17.12. Repetir a carga conservou o manifesto, a data e as três tabelas, sem acionar o gerador. A semente 2027 mudou níveis e correntes e preservou os pontos. O retorno a 2026 reproduziu os três conjuntos de linhas. As substituições de oceanografia preservaram o conteúdo e o manifesto de comércio com a semente 2031.

O controle de uma camada na boca encontrou oito ocorrências de cada rumo cardinal, com sinais e magnitudes correspondentes nos dois componentes. Seis alterações deliberadas foram detectadas: intensidade incoerente, quebra de periodicidade do nível, inversão de fase do canal, amplificação da camada profunda, remoção da passagem de 359° para 0° mantendo os vetores coerentes, e exclusão de uma observação profunda. A verificação independente mede a propagação entre pontos e o alinhamento da corrente de 8 m com a série de 2 m após dez minutos.

Os quatro testes unitários passaram. A integração verificou a operação conjunta dos cinco domínios em `small` e `medium` e a instalação de oceanografia ao lado dos quatro domínios existentes em uma base legada de teste. Os dados e os manifestos anteriores foram preservados.

O catálogo passou a 100 IDs únicos, com os destinos dos 100 links conferidos. Os 17 enunciados de oceanografia têm perfil mínimo `small`, com nove só SQL, seis híbridos e dois livres. Nas quatro combinações abaixo, o SQL de manutenção confirmou a população exigida pelos 17 enunciados. A resolução fica a cargo do aluno. [Enunciados](../challenges/README.md#oceanografia) · [Critérios de avaliação](maintenance.md#aceitação-dos-desafios-de-oceanografia)

### Medições do domínio de oceanografia

Cada linha corresponde a uma execução da aceitação. Os tempos abrangem carga via CLI, validação do domínio e verificação dos pré-requisitos dos desafios. Dados e índices somam, respectivamente, `pg_table_size` e `pg_indexes_size` das três tabelas. Outras verificações em projetos descartáveis executaram em paralelo durante parte das medições.

| Perfil | Semente | Pontos | Níveis | Correntes | Dados (bytes) | Índices (bytes) | Carga | Validação | População |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| small | 2027 | 3 | 8.640 | 17.280 | 2.113.536 | 860.160 | 0,53 s | 0,28 s | 4,03 s |
| small | 2026 | 3 | 8.640 | 17.280 | 2.113.536 | 860.160 | 0,61 s | 0,27 s | 4,54 s |
| medium | 2026 | 18 | 51.840 | 103.680 | 10.436.608 | 4.931.584 | 1,63 s | 0,60 s | 3,33 s |
| large | 2026 | 120 | 345.600 | 691.200 | 65.486.848 | 32.645.120 | 8,11 s | 2,15 s | 4,18 s |

Em um segundo volume descartável, carreguei os três perfis em sequência com a semente 2026. O Docker informou 16.709.971.968 bytes de memória disponível ao motor. Os máximos abaixo são amostras de uso do disco durante carga, validação e verificação de população. O diretório de dados inclui o WAL. O contador de temporários mede bytes escritos durante cada etapa.

| Perfil | Amostras | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária (bytes) |
|---|---:|---:|---:|---:|
| small | 12 | 50.032 | 16.396 | 0 |
| medium | 12 | 82.940 | 32.780 | 4.500.412 |
| large | 28 | 358.040 | 163.852 | 92.014.126 |

## Lote 7 · Logística e operações (2026-11-27)

Em PostgreSQL 17.12, a suíte de logística carregou o domínio sozinho e depois ao lado de comércio com outra semente. A repetição da mesma carga conservou fatos e manifesto. A semente 2027 mudou viagens, expedições e eventos. O retorno à semente 2026 reproduziu o conteúdo original das cinco tabelas. A substituição de logística preservou os fatos e o manifesto de comércio.

A aceitação conferiu os pré-requisitos dos 18 enunciados em `small` (2026 e 2027), `medium` e `large` (2026). Nos quatro dias de plantão, a suíte verificou alocações pontuais, o limite mínimo de palete-quilômetros e uma antecipação por mudança de corredor. Propostas com carga ausente, repetida ou alheia, trecho desconectado, partida anterior à liberação ou excesso de lotação foram recusadas. Um controle na primeira segunda-feira aceitou transferência de exatamente 20 minutos e entrega ao meio-dia. Um minuto adicional em cada chegada produziu três falhas de conexão e uma de prazo.

Cinco alterações controladas nos dados acionaram as verificações de volume, cronologia, continuidade da rota, capacidade e atrasos no pico. Os quatro testes unitários passaram. A integração geral passou, incluindo carga conjunta dos seis domínios em `medium`, migração de metadados legados, concorrência e rollback. Todas as operações no banco ocorreram em projetos Compose descartáveis.

O catálogo soma 118 IDs únicos. Os 118 destinos do índice foram conferidos. Logística acrescenta 11 desafios só SQL, cinco híbridos e dois livres, todos disponíveis em `small`. [Desafios](../challenges/README.md#logística-e-operações) · [Critérios de avaliação](maintenance.md#aceitação-dos-desafios-de-logística)

### Medições do domínio de logística

Contagens da semente 2026. Dados e índices correspondem à soma de `pg_table_size` e `pg_indexes_size`, respectivamente, nas cinco tabelas.

| Perfil | Pontos | Trechos | Viagens | Expedições | Eventos | Total de linhas | Dados (bytes) | Índices (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| small | 4 | 4 | 140 | 152 | 608 | 908 | 106.496 | 155.648 |
| medium | 64 | 64 | 2.240 | 2.432 | 9.728 | 14.528 | 1.073.152 | 630.784 |
| large | 512 | 512 | 17.920 | 19.456 | 77.824 | 116.224 | 8.519.680 | 4.030.464 |

Em outro volume descartável, os três perfis foram carregados em sequência. O tempo de carga inclui geração e COPY. A coluna de população mede o SQL de pré-requisitos dos desafios. Os máximos de disco são amostras coletadas durante essas três operações e o diretório de dados inclui o WAL. O Docker informou 16.709.971.968 bytes de memória disponíveis ao motor. Outras suítes usaram o mesmo motor durante as medições.

| Perfil | Carga | Validação | População | Amostras | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|
| small | 0,45 s | 0,25 s | 0,19 s | 3 | 47.388 | 16.396 | 0 |
| medium | 0,60 s | 0,28 s | 0,20 s | 4 | 49.388 | 16.396 | 0 |
| large | 2,01 s | 1,42 s | 0,30 s | 12 | 78.036 | 32.780 | 0 |

## Lote 8 · Infraestrutura computacional (2026-11-27)

Em PostgreSQL 17.12, a aceitação de `infra` instalou o domínio em uma base vazia, repetiu a carga com o gerador bloqueado e conferiu os checksums das seis tabelas e o manifesto. A troca de 2026 para 2027 mudou as amostras. A volta a 2026 reproduziu o conteúdo inicial. As substituições preservaram os dados, o manifesto e a data da carga de comércio.

A suíte conferiu uma hora de saturação de uma réplica com 360.000 requisições atendidas e 120 núcleos-minuto de CPU. Na lacuna de terça às 02h15, a sonda respondeu. Na interrupção de quinta, duas sondas consecutivas falharam e o coletor registrou atendimento zero, com resposta normal nos intervalos adjacentes.

O validador rejeitou oito alterações independentes envolvendo capacidade do host, duração do incidente, horário da sonda, perda de amostra, disponibilidade durante a lacuna, limite de memória, latência na saturação e contraste de demanda com a janela anterior. Um controle separado ocupou a reserva ociosa da segunda réplica e a verificação de população identificou a perda do cenário de I10.

Passaram os quatro testes unitários e a integração geral, incluindo a carga conjunta dos sete domínios em `medium` e a instalação de infraestrutura ao lado dos seis anteriores em uma base legada descartável. Foram conferidos 135 IDs únicos e seus arquivos de destino. Os 17 enunciados de infraestrutura têm perfil mínimo `small`, com 11 só SQL, quatro híbridos e dois livres. A suíte verificou os pré-requisitos das investigações nas quatro cargas abaixo. [Catálogo](../challenges/README.md#infraestrutura-computacional) · [Critérios de avaliação](maintenance.md#aceitação-dos-desafios-de-infraestrutura)

### Medições do domínio de infraestrutura

Cada linha resume uma carga pela CLI, sua validação e a verificação de população. Os bytes de dados e de índices somam, respectivamente, `pg_table_size` e `pg_indexes_size` das seis tabelas. Outras verificações usaram o mesmo motor durante parte da medição.

| Perfil | Semente | Linhas | Dados (bytes) | Índices (bytes) | Carga | Validação | População |
|---|---:|---:|---:|---:|---:|---:|---:|
| small | 2027 | 5.396 | 581.632 | 311.296 | 0,43 s | 0,26 s | 0,21 s |
| small | 2026 | 5.396 | 581.632 | 311.296 | 0,55 s | 0,25 s | 0,17 s |
| medium | 2026 | 43.154 | 3.145.728 | 1.490.944 | 0,78 s | 0,32 s | 0,26 s |
| large | 2026 | 345.218 | 21.561.344 | 11.010.048 | 3,07 s | 0,90 s | 0,78 s |

| Perfil (2026) | Hosts | Serviços | Réplicas | Amostras | Sondas | Incidentes |
|---|---:|---:|---:|---:|---:|---:|
| small | 2 | 2 | 4 | 2.684 | 2.688 | 16 |
| medium | 16 | 2 | 32 | 21.472 | 21.504 | 128 |
| large | 128 | 2 | 256 | 171.776 | 172.032 | 1.024 |

Em outro volume descartável, o domínio foi carregado nos três perfis em sequência com a semente 2026. O Docker informou 16.709.971.968 bytes de memória disponível. Os máximos de disco são amostras de `du -sk` durante carga, validação e verificação de população. O diretório de dados inclui o WAL. A escrita temporária mede a diferença de `pg_stat_database.temp_bytes` entre o início e o fim de cada perfil.

| Perfil | Amostras de disco | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária (bytes) |
|---|---:|---:|---:|---:|
| small | 3 | 48.076 | 16.396 | 0 |
| medium | 4 | 51.664 | 16.396 | 0 |
| large | 14 | 138.864 | 65.548 | 42.942.928 |

## Lote 9 · Benchmark e otimização (2026-11-27)

Em PostgreSQL 17.12, a aceitação em volume descartável instalou `benchmark` isoladamente e repetiu a carga com a geração bloqueada. A semente 2027 alterou os eventos e preservou as contas. A volta à semente 2026 reproduziu as duas tabelas. O domínio de comércio manteve seu conteúdo e manifesto durante a troca de perfis de benchmark.

O SQL verificou o cadastro, a grade temporal, as frequências das contas e a presença das falhas. Quatro alterações controladas acionaram a validação, incluindo a perda de um evento, a troca da conta de um evento, a substituição de uma conta rara por outra e a remoção de uma falha sem excluir sua linha. O caso de controle verificou o fim exclusivo, a ordem com empate de horário e a contagem e o volume transmitido.

Os quatro testes unitários e a integração geral passaram. A integração cobriu os oito domínios juntos em `small` e `medium` e acrescentou benchmark a um banco descartável de teste com os sete domínios anteriores, preservando seu conteúdo e seus manifestos. O catálogo tem 150 IDs únicos com seus destinos conferidos. A suíte verificou os pré-requisitos dos novos enunciados nos perfis aplicáveis. São dez só SQL, quatro híbridos e um livre. [Desafios](../challenges/README.md#benchmark-e-otimização) · [Critérios de avaliação](maintenance.md#aceitação-dos-desafios-de-benchmark)

### Medições do domínio de benchmark

Cada perfil tem 204 contas. A tabela soma `pg_table_size` e `pg_indexes_size` nas duas relações. A coluna de índices candidatos mede seu espaço durante o experimento. A suíte conferiu o retorno aos índices iniciais após o `ROLLBACK`.

| Perfil | Semente | Eventos | Dados (bytes) | Índices iniciais (bytes) | Índices candidatos (bytes) | Carga | Validação | População |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| small | 2027 | 20.000 | 1.646.592 | 483.328 | — | 0,47 s | 0,22 s | 0,16 s |
| small | 2026 | 20.000 | 1.646.592 | 483.328 | 999.424 | 0,50 s | 0,21 s | 0,16 s |
| medium | 2026 | 500.000 | 34.152.448 | 11.272.192 | 23.953.408 | 3,14 s | 0,40 s | 0,32 s |
| large | 2026 | 4.000.000 | 273.227.776 | 89.874.432 | 191.119.360 | 22,51 s | 1,98 s | 1,04 s |

O workload v1 retornou os mesmos resultados nos oito casos em cada um dos três perfis medidos. A comparação manteve as estatísticas da tabela e usou um aquecimento e cinco repetições por fase. O Docker informou 16 CPUs lógicas e 16.709.963.776 bytes de memória total no WSL2. Os JSONs locais em `workspace/benchmark/lote-9/` registram amostras, planos, estatísticas e definições dos índices. A suíte permite reproduzi-los com `python3 tests/benchmark_acceptance.py --reports workspace/benchmark/aceitacao`. [Protocolo](benchmark.md)

| Caso em `large` | Mediana inicial (ms) | Mediana com índices (ms) | Acesso com índices disponíveis |
|---|---:|---:|---|
| Histórico recente da conta mais ativa | 242,250 | 0,024 | Índice por conta e ordem temporal |
| Janela de dez minutos | 104,798 | 0,213 | Índice temporal |
| Falhas em 30 minutos | 69,890 | 0,017 | Índice parcial de falhas |
| Janela de 75% da carga | 193,642 | 185,539 | Varredura sequencial |

Os intervalos das cinco medições da janela ampla se sobrepuseram. A ordem fixa das fases e o aquecimento limitam a interpretação a esta campanha local. A calibração dos oito domínios e o orçamento de 40 GB pertencem ao lote 10.

Em outro volume descartável, a carga e a validação dos perfis ocorreram em sequência. Os máximos abaixo são amostras de `du -sk`. O diretório de dados inclui o WAL. A escrita temporária é a diferença em `pg_stat_database.temp_bytes` por perfil. A criação dos índices candidatos foi medida separadamente pelo tamanho de cada índice no relatório.

| Perfil | Amostras | Máximo do diretório de dados (KiB) | Máximo de WAL (KiB) | Escrita temporária (bytes) |
|---|---:|---:|---:|---:|
| small | 4 | 49.168 | 16.396 | 0 |
| medium | 9 | 159.068 | 81.932 | 770.048 |
| large | 51 | 937.584 | 507.916 | 36.216.832 |

## Lote 10 · Aceitação do conjunto completo

Campanha de 27 de novembro de 2026 com PostgreSQL 17.12, 16 CPUs lógicas e 16.709.963.776 bytes de RAM disponíveis ao Docker no WSL2. Cada perfil usou um projeto Compose descartável próprio e semente 2026. As suítes por domínio concorreram com parte da campanha. Os tempos refletem essa execução local.

Passaram quatro testes unitários, a integração geral e as oito suítes de aceitação específicas. A campanha conjunta executou a validação dos oito domínios e os verificadores independentes de população nos três perfis. O catálogo contém 150 IDs únicos e 150 arquivos válidos. A cobertura por perfil mínimo foi de 143 desafios em `small`, cinco em `medium` e dois em `large`. A revisão retirou dos enunciados T07 e O13 detalhes da resolução e preservou as perguntas e IDs.

### Contagens medidas no banco

| Domínio | small | medium | large |
|---|---:|---:|---:|
| commerce | 6.110 | 147.424 | 1.455.733 |
| telemetry | 10.924 | 127.006 | 1.235.488 |
| finance | 2.508 | 41.133 | 411.033 |
| weather | 52.504 | 210.016 | 1.260.118 |
| ocean | 25.923 | 155.538 | 1.036.920 |
| logistics | 908 | 14.528 | 116.224 |
| infra | 5.396 | 43.154 | 345.218 |
| benchmark | 20.204 | 500.204 | 4.000.204 |
| **Total** | 124.477 | 1.239.003 | 9.860.938 |

### Tamanho e custo da carga conjunta

| Perfil | Dados (bytes) | Índices (bytes) | Banco (bytes) | Carga (s) | Validação (s) | População (s) |
|---|---:|---:|---:|---:|---:|---:|
| small | 10.985.472 | 4.210.688 | 23.656.115 | 1,54 | 0,54 | 6,10 |
| medium | 92.135.424 | 33.005.568 | 133.600.947 | 11,68 | 2,45 | 6,18 |
| large | 715.120.640 | 254.205.952 | 977.852.083 | 99,99 | 18,50 | 19,86 |

| Perfil | Amostras | Pico PGDATA (KiB) | Pico WAL (KiB) | Temporários escritos (bytes) | Pico de memória do contêiner (bytes) |
|---|---:|---:|---:|---:|---:|
| small | 14 | 78.880 | 32.780 | 6.991.744 | 137.367.552 |
| medium | 33 | 351.784 | 163.852 | 87.042.078 | 467.615.744 |
| large | 215 | 2.371.280 | 1.048.588 | 1.148.970.207 | 2.686.140.416 |

Dados incluem heap e estruturas auxiliares de cada tabela. O tamanho do banco inclui catálogos e metadados. PGDATA já inclui WAL e temporários ativos. Temporários escritos são uma contagem acumulada. A carga transmite os dados diretamente ao PostgreSQL e os tempos de carga incluem migrations, geração e COPY. O pico de memória do contêiner inclui cache do sistema e exclui o processo gerador no host.

A escala cotidiana continua sendo `small`, com 23,66 MB de banco. As dimensões existentes cobrem os desafios e `medium` e `large` ficam disponíveis para uso independente por domínio. Juntos, os oito domínios em `large` ocupam 977,85 MB de banco. As metas antigas de linhas e o orçamento de 40 GB são referências históricas. O planejamento vigente usa aproximadamente 60 GB persistentes para dados sintéticos e reais, com espaço de trabalho, WAL, backups e staging contabilizados à parte.

O relatório por tabela foi salvo localmente em `workspace/acceptance/phase-one.json`. [Reproduzir a campanha](maintenance.md#verificação)
