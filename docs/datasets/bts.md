# BTS Airline On-Time Performance · partidas de Chicago

O recorte reúne partidas programadas com origem em Chicago O’Hare (`ORD`, ID 13930) ou Chicago Midway (`MDW`, ID 13232), de 1 a 31 de janeiro e de 1 a 31 de julho de 2024. Inclui todos os destinos nos dois arquivos mensais e mantém os registros cancelados e desviados. O produto **Reporting Carrier On-Time Performance** cobre voos domésticos sem escala operados pelas transportadoras que reportam ao BTS. A cobertura reflete as regras de reporte vigentes no ano. [Perfil da tabela](https://transtats.bts.gov/tables.asp?qo_vq=EFD) · [Diretiva de transportadoras de 2024](https://www.bts.gov/sites/bts.dot.gov/files/2023-11/Technical-Directive-No-38-Reporting-Carriers-2024-11022023.pdf)

## Dicionário

A view DuckDB `bts_flights` contém uma linha por registro de voo programado no CSV do BTS. A identificação no snapshot é o mês de `flight_date` junto com `source_row`, que conserva a posição antes do filtro por origem.

| Campo | Campo BTS | Tipo e significado |
|---|---|---|
| `source_row` | Posição no CSV | `UINTEGER`. Primeiro registro após o cabeçalho tem posição 1. |
| `flight_date` | `FlightDate` | `DATE`. Data de operação no arquivo mensal. |
| `carrier_id`, `carrier` | `DOT_ID_Reporting_Airline`, `Reporting_Airline` | `UINTEGER` e `VARCHAR`. ID federal e código da transportadora operadora. |
| `flight_number` | `Flight_Number_Reporting_Airline` | `VARCHAR`. Número conforme o CSV. |
| `origin_id`, `origin` | `OriginAirportID`, `Origin` | `UINTEGER` e `VARCHAR`. ID e código do aeroporto programado de origem. |
| `destination_id`, `destination` | `DestAirportID`, `Dest` | `UINTEGER` e `VARCHAR`. ID e código do aeroporto programado de destino, inclusive em voos desviados. |
| `scheduled_departure`, `actual_departure` | `CRSDepTime`, `DepTime` | `VARCHAR`. Horário local programado e registrado de saída do portão. |
| `scheduled_arrival`, `actual_arrival` | `CRSArrTime`, `ArrTime` | `VARCHAR`. Horário local programado e registrado de chegada ao portão. |
| `departure_delay_min`, `arrival_delay_min` | `DepDelay`, `ArrDelay` | `SMALLINT`. Diferenças em minutos fornecidas pelo BTS. Valor negativo indica antecipação. |
| `cancelled`, `cancellation_code` | `Cancelled`, `CancellationCode` | `UTINYINT` e `VARCHAR`. Indicador 0 ou 1 e código do motivo do cancelamento. |
| `diverted`, `diversion_reached_destination` | `Diverted`, `DivReachedDest` | `UTINYINT`. Indicadores 0 ou 1. O segundo se aplica aos desvios e indica se o voo chegou ao destino previsto. |
| `diversion_arrival_delay_min` | `DivArrDelay` | `SMALLINT`. Diferença em minutos na chegada ao destino previsto após um desvio. Valor negativo indica antecipação. |

- Os horários ficam no formato local `HHMM`, com zeros iniciais e `2400` preservados. Use as diferenças em minutos fornecidas pelo BTS. Os horários de origem e destino podem pertencer a fusos e datas locais diferentes. [Campos oficiais e lookup](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=b0-gvzr&gnoyr_VQ=FGJ)
- Campos vazios do CSV viram `NULL`. A chegada de um voo desviado usa a medição própria de desvio quando chega ao destino previsto. Um cancelamento pode ter registro de partida. Os códigos de motivo são `A` (transportadora), `B` (meteorologia), `C` (sistema de aviação nacional) e `D` (segurança). [Lookup de cancelamentos](https://www.transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_PNaPRYYNgVba)

## Acesso offline

Na raiz do repositório, abra Python ou Jupyter e execute o exemplo para conferir a leitura local.

```python
from real_data.bts import connect

with connect() as db:
    db.table("bts_flights").limit(5).show()
```

Para reproduzir, a aquisição consulta os dois ZIPs mensais do TranStats. Os comandos seguintes usam o snapshot local. Se já houver um snapshot nesta instalação, use o identificador em `data/bts/current` e execute somente a preparação e a validação.

```bash
SNAPSHOT=$(uv run --no-sync python -m real_data bts acquire)
uv run --offline --no-sync python -m real_data bts prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data bts validate
```

## Procedência e condições de uso

O Bureau of Transportation Statistics, U.S. Department of Transportation, distribui os ZIPs mensais publicamente por HTTPS. Cada arquivo contém o CSV nacional e o dicionário `readme.html`. A política de gestão de dados do DOT descreve a reutilização e o regime de domínio público dos dados produzidos pelo departamento nos EUA. O dicionário dos ZIPs e a ficha do produto consultados não indicam uma licença específica para esse download. Cite o BTS, o produto **Reporting Carrier On-Time Performance** e os meses usados. O laboratório guarda o recorte e os originais localmente. [Distribuição mensal](https://www.transtats.bts.gov/PREZIP/) · [Política do DOT, seção 34.4.26](https://www.transportation.gov/sites/dot.gov/files/2023-04/Policy%20-%20Data%20Management%20-%201351.34.pdf)

[Aceitação e cobertura medida](bts-acceptance.md) · [Desafios de aviação](../../challenges/real/README.md#aviação--bts-airline-on-time-performance)
