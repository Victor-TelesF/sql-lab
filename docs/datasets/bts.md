# BTS Airline On-Time Performance · voos domésticos dos EUA

A view DuckDB `bts_flights` traz todos os voos domésticos sem escala que as companhias dos EUA reportaram ao Bureau of Transportation Statistics, no produto **Reporting Carrier On-Time Performance**: 184.117.638 registros em 349 meses, de outubro de 1987 a dezembro de 1989 e de janeiro de 2000 a outubro de 2026. Inclui os voos cancelados e desviados. [Perfil da tabela](https://transtats.bts.gov/tables.asp?qo_vq=EFD) · [Desafios de aviação](../../challenges/real/README.md#aviação--bts-airline-on-time-performance)

**Lacuna de 1990 a 1999.** O TranStats não distribui esses anos nos arquivos mensais prontos: os 120 endereços respondem 404. Uma série histórica precisa tratar 1989 e 2000 como blocos separados.

| Medida | Resultado |
|---|---|
| Registros | 184.117.638 |
| Cancelados | 3.485.633 |
| Desviados | 432.916 |
| Companhias | 34 identificadores federais |
| Aeroportos | 441 |
| Espaço | 8,4 GB em ZIPs e 3,7 GB em Parquet |

## Dicionário

Cada linha é um registro de voo programado. O mês de `flight_date` com `source_row` identifica o registro.

| Campo | Campo BTS | Tipo e significado |
|---|---|---|
| `source_row` | Posição no CSV | `UINTEGER`. O primeiro registro após o cabeçalho do mês tem posição 1. |
| `flight_date` | `FlightDate` | `DATE`. Data do voo. |
| `carrier_id`, `carrier` | `DOT_ID_Reporting_Airline`, `Reporting_Airline` | `UINTEGER` e `VARCHAR`. ID federal e código único da companhia operadora. Quando um código foi reutilizado, o antigo leva sufixo, como `PA (1)`. |
| `flight_number` | `Flight_Number_Reporting_Airline` | `VARCHAR`. Número conforme o CSV. |
| `origin_id`, `origin` | `OriginAirportID`, `Origin` | `UINTEGER` e `VARCHAR`. ID e código do aeroporto de origem. |
| `origin_city`, `origin_state` | `OriginCityName`, `OriginState` | `VARCHAR`. Cidade e sigla do estado. A sigla é nula em voos de territórios, como Porto Rico e Guam. |
| `destination_id`, `destination` | `DestAirportID`, `Dest` | `UINTEGER` e `VARCHAR`. ID e código do destino programado, inclusive em voos desviados. |
| `destination_city`, `destination_state` | `DestCityName`, `DestState` | `VARCHAR`. Cidade e sigla do estado. A sigla é nula em voos de territórios, como Porto Rico e Guam. |
| `tail_number` | `Tail_Number` | `VARCHAR`. Matrícula da aeronave. |
| `distance_miles` | `Distance` | `SMALLINT`. Distância entre os aeroportos, em milhas. |
| `scheduled_departure`, `actual_departure` | `CRSDepTime`, `DepTime` | `VARCHAR`. Saída do portão, programada e registrada, no horário local da origem. |
| `scheduled_arrival`, `actual_arrival` | `CRSArrTime`, `ArrTime` | `VARCHAR`. Chegada ao portão, programada e registrada, no horário local do destino. |
| `wheels_off`, `wheels_on` | `WheelsOff`, `WheelsOn` | `VARCHAR`. Decolagem e pouso, no horário local de cada aeroporto. |
| `departure_delay_min`, `arrival_delay_min` | `DepDelay`, `ArrDelay` | `SMALLINT`. Diferença em minutos fornecida pelo BTS. Negativo é antecipação. |
| `taxi_out_min`, `taxi_in_min` | `TaxiOut`, `TaxiIn` | `SMALLINT`. Minutos entre portão e decolagem e entre pouso e portão. |
| `scheduled_elapsed_min`, `actual_elapsed_min`, `air_time_min` | `CRSElapsedTime`, `ActualElapsedTime`, `AirTime` | `SMALLINT`. Duração programada e registrada, de portão a portão, e tempo no ar. |
| `cancelled`, `cancellation_code` | `Cancelled`, `CancellationCode` | `UTINYINT` e `VARCHAR`. Indicador 0 ou 1 e motivo do cancelamento. |
| `carrier_delay_min`, `weather_delay_min`, `nas_delay_min`, `security_delay_min`, `late_aircraft_delay_min` | `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay` | `SMALLINT`. Minutos de atraso atribuídos à companhia, ao clima, ao sistema de aviação, à segurança e à chegada tardia da aeronave. |
| `diverted`, `diversion_reached_destination` | `Diverted`, `DivReachedDest` | `UTINYINT`. Indicadores 0 ou 1. O segundo diz se o voo desviado chegou ao destino previsto. |
| `diversion_landings` | `DivAirportLandings` | `UTINYINT`. Pousos em aeroportos de desvio. |
| `diversion_arrival_delay_min`, `diversion_elapsed_min` | `DivArrDelay`, `DivActualElapsedTime` | `SMALLINT`. Atraso e duração do voo desviado que chegou ao destino previsto. |
| `diversion_distance_miles` | `DivDistance` | `SMALLINT`. Milhas entre o destino previsto e o último aeroporto do desvio. Zero quando chegou ao destino. |

**Cuidados**

- Os horários ficam no formato local `HHMM`, com zeros iniciais e `2400` preservados. Origem e destino podem ter fusos e datas diferentes. Use as diferenças em minutos fornecidas pelo BTS.
- Campos vazios do CSV viram `NULL`. A chegada de um voo desviado usa os campos próprios de desvio. Um cancelamento pode ter registro de partida.
- Vários campos começam depois de 1987. Matrícula, táxi, decolagem, pouso e tempo no ar existem desde janeiro de 2000. Motivo do cancelamento e causas do atraso, desde junho de 2003. Detalhes de desvio, desde outubro de 2008. Antes disso são nulos.
- Cerca de 2,9 milhões de matrículas de 2001 e 2002 vieram corrompidas da fonte, como `äNKNOæ`. O texto foi preservado.
- Há medições implausíveis na fonte, como tempo no ar negativo. Elas não foram corrigidas.
- Os motivos de cancelamento são `A` (companhia), `B` (meteorologia), `C` (sistema de aviação nacional) e `D` (segurança). [Lookup de cancelamentos](https://www.transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_PNaPRYYNgVba)
- Só reportam as companhias acima do limite de receita definido pelo órgão, e a lista muda com os anos. Uma variação no total de voos pode vir da entrada ou saída de uma companhia. [Diretiva de 2024](https://www.bts.gov/sites/bts.dot.gov/files/2023-11/Technical-Directive-No-38-Reporting-Carriers-2024-11022023.pdf)
- Use `carrier_id` e os IDs de aeroporto em comparações entre anos, porque os códigos podem ser reutilizados.
- Os ZIPs têm 109 campos. Ficaram fora os derivados (faixas de atraso, trimestre, dia da semana), os códigos geográficos adicionais, o retorno ao portão e o detalhe de cada aeroporto de desvio.

## Recorte dos desafios

BT01 a BT04 usam as partidas de Chicago O’Hare (`ORD`, ID 13930) e Midway (`MDW`, ID 13232) em janeiro e julho de 2024. São 58.622 linhas.

Até 29/12/2026, a view tinha só esse recorte. As 58.622 linhas, nos 20 campos antigos, foram conferidas como idênticas às da view atual. [Aceitação da época](bts-acceptance.md)

## Conferência

`tests/bts_acceptance.py --all` relê os 349 CSVs com Polars, sem passar pela carga, e exige as mesmas linhas, ordem e valores nas 41 colunas. Sem `--all`, compara nove meses. O teste também cobre a repetição da carga, a recusa de um ZIP alterado e a de um Parquet alterado.

## Acesso offline

Na raiz do repositório, abra Python ou Jupyter:

```python
from real_data.bts import connect

with connect() as db:
    db.table("bts_flights").limit(5).show()
```

O Parquet tem um arquivo por mês. Um filtro em `flight_date` lê só os meses necessários. No DataGrip, a mesma tabela está em `data/lab.duckdb`. [Guia](../datagrip.md)

Para reproduzir, a aquisição baixa os 349 ZIPs do TranStats e confere cada um com a lista em `real_data/bts_archives.csv`. Com `--from-directory PASTA`, usa ZIPs já baixados. O snapshot atual é `e11656ae1d33803c5e46e6ef802f95d1e8e8bf8c6c613b918fdb20ba001c80da`.

```bash
SNAPSHOT=$(uv run --no-sync python -m real_data bts acquire)
uv run --offline --no-sync python -m real_data bts prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data bts validate
```

## Procedência e condições de uso

O Bureau of Transportation Statistics, U.S. Department of Transportation, distribui os ZIPs mensais publicamente por HTTPS. Cada arquivo contém o CSV nacional e o dicionário `readme.html`. A política de gestão de dados do DOT descreve a reutilização e o regime de domínio público dos dados produzidos pelo departamento nos EUA. O dicionário dos ZIPs e a ficha do produto consultados não indicam uma licença específica para esse download. Cite o BTS, o produto **Reporting Carrier On-Time Performance** e os meses usados. O laboratório guarda os originais e o Parquet localmente. [Distribuição mensal](https://www.transtats.bts.gov/PREZIP/) · [Política do DOT, seção 34.4.26](https://www.transportation.gov/sites/dot.gov/files/2023-04/Policy%20-%20Data%20Management%20-%201351.34.pdf)

[Aceitação do recorte de Chicago](bts-acceptance.md) · [Desafios de aviação](../../challenges/real/README.md#aviação--bts-airline-on-time-performance)
