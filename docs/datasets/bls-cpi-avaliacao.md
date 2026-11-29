# CPI-U dos Estados Unidos — avaliação de aquisição

Em 29/11/2026, a API pública do U.S. Bureau of Labor Statistics (BLS) devolveu HTTP 200 e `REQUEST_SUCCEEDED` para a série mensal `CUUR0000SA0`, com `startyear=2015` e `endyear=2024`, sem credenciais. A série acompanha o conjunto de itens para consumidores urbanos na média das cidades dos EUA, sem ajuste sazonal. A base 1982–84 vale 100. [Consulta à API](https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0?startyear=2015&endyear=2024) · [Identificação da série](https://www.bls.gov/cpi/factsheets/cpi-series-ids.htm)

## Referência independente e cobertura

O suplemento histórico de dezembro de 2024 publica uma linha por ano e doze colunas de níveis mensais. A requisição direta do PDF pelo terminal retornou HTTP 403. Pela versão consultável do documento, extraí as dez linhas de 2015 a 2024 da tabela mensal para CSV. O cabeçalho é `year,jan,feb,mar,apr,may,jun,jul,aug,sep,oct,nov,dec`. O arquivo usa UTF-8, separador vírgula, três casas decimais e quebras de linha LF, incluindo a última. O CSV é uma extração local do suplemento. [Tabela mensal original](https://www.bls.gov/cpi/tables/supplemental-files/historical-cpi-u-202412.pdf)

Em processo sem rede, a comparação por ano e mês coincidiu nos **120 valores decimais**, com 12 meses por ano, sem duplicatas ou lacunas. Os níveis variaram de 233,707 a 315,664 pontos. A conferência verifica a leitura da API usando outra publicação do mesmo produtor. A série permite estudar mudanças de preços agregadas. Comparações por cidade, composição da cesta e experiência de famílias individuais exigem dados adicionais.

## Arquivos e decisão

Os dois arquivos preservados em `data/bls_cpi-pilot/2026-11-29/` ocupavam 20.480 bytes alocados no diretório do piloto. Antes da aquisição havia 987.576.221.696 bytes disponíveis no checkout e 8.354.807.808 bytes em `/tmp`.

| Arquivo | Procedência | Bytes | SHA-256 |
|---|---|---:|---|
| `index.json` | Resposta original da API | 10.703 | `c35dc451f855c918dcf1594b04231ae464a4593cc4c80e55ee260b5ca0dcd4dc` |
| `bls-202412-monthly.csv` | Dez linhas da tabela mensal do suplemento | 1.063 | `cd7fbff66c4cb81629adbdeb0ce9276e426cd4b842fac412a61bf3eebaf50780` |

O BLS declara os dados publicados de domínio público e solicita crédito. A atribuição do recorte é *U.S. Bureau of Labor Statistics, Consumer Price Index for All Urban Consumers, U.S. city average, all items, série CUUR0000SA0*. A avaliação aprovou a instalação em PostgreSQL pela cobertura integral, referência independente e espaço disponível. O lote de avaliação encerrou com 19 fontes instaladas e 226 desafios. [Política de reuso do BLS](https://www.bls.gov/bls/linksite.htm)
