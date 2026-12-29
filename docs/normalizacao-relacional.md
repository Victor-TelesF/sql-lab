# Revisão relacional do SQL Lab

A revisão de 28/11/2026 tratou sete domínios em lotes. As cargas foram convertidas e comparadas em projetos PostgreSQL descartáveis, com os snapshots locais e o gerador anteriormente versionado como referências. O volume de estudo foi consultado em modo de leitura.

## Granularidade e equivalência

| Domínio | Modelo adotado | Evidência de equivalência |
|---|---|---|
| [Logística](data-dictionary.md#logística-e-operações) | Uma alocação por carga e etapa. A viagem determina os horários e a carga determina o volume. A view de eventos produz os marcos para análise temporal. | A migration comparou as linhas nos dois sentidos. Foram 608 eventos em cada semente `small` (2026 e 2027), 9.728 em `medium` e 77.824 em `large`. A conversão manteve o instante de carga e reverteu quando um volume antigo divergiu. |
| [EIA-930](datasets/eia930.md) | Uma autoridade por código, um balanço por autoridade e hora, um fluxo por hora informante e contraparte e uma geração por categoria e hora informante. | 69 autoridades, 535.824 balanços e 2.591.280 fluxos. A comparação com os quatro CSVs conferiu as relações legadas e a distribuição horária. A comparação independente das séries de geração conferiu todos os valores publicados, imputados e ajustados nos dois semestres. |
| [Exoplanetas](datasets/exoplanets.md) | Um hospedeiro por nome e um planeta por nome, com FK do planeta. Contagem de catálogo, distância e respectiva referência dependem do hospedeiro. | 3.403 hospedeiros e 4.061 planetas. Os 12 campos recompostos coincidiram com o TAP. A carga rejeitou um total conflitante de hospedeiro e um raio negativo. |
| [BEA](datasets/bea.md) | Uma divulgação por data e uma estimativa por divulgação e trimestre observado. O ano de referência, a etapa e o comunicado pertencem à divulgação. | 24 divulgações e 108 estimativas. Os níveis e taxas foram comparados com o NIPA. As tabelas dos comunicados conferiram 108 taxas e 90 níveis com sua precisão publicada. |
| [SEC](datasets/sec.md) | Uma empresa por CIK, um conceito por taxonomia e código, um documento por CIK e accession e um fato por documento, conceito, unidade e período. | Desde 29/12/2026, duas empresas, 1.203 conceitos, 153 documentos e 66.503 fatos. A junção recompõe as linhas de Company Facts e Submissions. No recorte dos desafios, a regressão confirmou 18 séries, 15 republicações com o mesmo valor e seis com mudança. |
| [Core Argo](datasets/argo.md) | Um arquivo NetCDF por caminho, com par único de centro e flutuador, e um perfil por arquivo e posição na dimensão `N_PROF`. | Os 301 arquivos e os 7.919 perfis recompuseram o catálogo anterior. A leitura de amostras conferiu a associação ao arquivo científico. |
| [GHCN-Daily](datasets/ghcn.md) | Uma estação por identificador do cadastro NOAA e uma observação por estação, data e variável. A observação referencia a estação por FK. | Conferido com seis estações e 177.382 linhas diárias, hoje dentro de `ghcn_br`. As 91.704 medições coincidiram com os CSVs independentes. O cadastro saiu das estatísticas do manifesto e passou à tabela. |

A revisão manteve as versões históricas das estimativas de PIB e as republicações financeiras, inclusive quando o valor se repete. Nos exoplanetas, a contagem registrada para o sistema inteiro pode exceder o número de planetas selecionados. Valores vazios e referências de origem foram preservados. A view diária do GHCN continua convertendo as unidades para a leitura analítica, com os valores em décimos e os indicadores de qualidade disponíveis na tabela de observações.

## Custo do modelo EIA-930

A carga produziu 2.397.582 linhas de geração no primeiro semestre (nove categorias por hora) e 4.310.816 no segundo (16 categorias por hora). Em 4.234.408 linhas as três séries estão nulas. Em 488.612 linhas o valor publicado é zero. As categorias que não constavam do leiaute da hora ficam sem linha. As duas formas de ausência podem ser distinguidas sem inferir geração zero.

A medição em PostgreSQL 17.12 incluiu dados e índices. Balanço e intercâmbio passaram de 480,81 MB para 396,65 MB. Com autoridades e geração, o total passou a 1.387,03 MB. A primeira carga legada levou 38 s e a conversão levou 146 s, incluindo a comparação da carga anterior. Três consultas de controle mantiveram seus resultados. Em execuções individuais com `EXPLAIN ANALYZE`, a consulta de demanda da CISO passou de 4,6 para 2,2 ms, o intercâmbio CISO–BPAT de 16,3 para 16,4 ms e a cobertura solar de junho e julho de 1,4 para 11,0 ms. Os tempos descrevem aquelas execuções no ambiente de teste. WAL, arquivos temporários e snapshots ficam fora dessa soma.

No banco principal da regressão integrada, uma leitura ao fim das comparações de grande volume registrou 3.179.039.776 bytes escritos em temporários desde a criação, 2.393.650.248 bytes de WAL gerado e 1.073.741.824 bytes alocados em `pg_wal` naquele instante. A medição abrange os domínios sintéticos e as fontes PostgreSQL da rodada. Nenhum backup foi criado pela execução.

## Demais domínios

- Oceanografia sintética mantém pontos, níveis por ponto e instante, e correntes por ponto, profundidade e instante. Os componentes publicados são arredondados. De 691.200 correntes no perfil grande, 129.224 módulos e 145.736 direções diferiram do recálculo com os componentes já arredondados. Os valores publicados preservam informação do vetor antes desse arredondamento. [Dicionário](data-dictionary.md#oceanografia)
- Comércio preserva preços e custos históricos dos itens. Telemetria bruta conserva cada recebimento, inclusive duplicidades e chaves desconhecidas que servem aos exercícios. Meteorologia, infraestrutura, finanças sintéticas e benchmark mantêm observações e eventos em suas granularidades. [Dicionário](data-dictionary.md)
- ComCat, WDI e MRTS guardam fatos com chaves de evento ou de série e período. No DuckDB, as zonas da NYC TLC já ficam separadas. Os códigos repetidos de aeroportos e transportadoras na BTS e os nomes de pagadores no CMS pertencem às projeções analíticas verificadas contra as publicações. A conferência identificou 167 códigos de aeroporto, 13 de transportadora e 277 de pagador sem rótulos divergentes nos recortes da época, antes da ampliação da BTS em 29/12/2026. Gaia, SDSS, RIPE RIS, FAF e OPSD mantêm o grão científico, de evento ou de série das cargas. [Catálogo](datasets/README.md)

## Atualização das instalações

A versão anterior da migration de Logística continua no histórico para que a CLI confira seu checksum. A migration seguinte converte uma instalação existente. As fontes reais convertem o próprio schema em transação quando se executa `prepare` com o snapshot ativo local. A conversão mantém o instante de publicação. [Comandos](datasets/operations.md#atualizar-o-modelo-relacional-de-uma-carga-existente)

## Regressão executada

Os quatro testes unitários e `tests/integration.py` passaram. As suítes individuais de aceitação dos oito domínios sintéticos passaram. A suíte `tests/phase_one_acceptance.py` conferiu integridade e pré-requisitos dos 150 desafios sintéticos em `small`, `medium` e `large`. O teste integrado `tests/real_data_acceptance.py` passou em um namespace sem rede externa, com os nove recortes PostgreSQL preparados em um projeto descartável e os oito recortes DuckDB lidos dos snapshots locais. A aceitação também executou reproduções isoladas e mutações para verificar os caminhos de falha.
