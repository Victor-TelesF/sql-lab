# NYC TLC · Yellow Taxi

A carga reúne **41.169.720 registros de viagens** dos 12 Parquet mensais de 2024 e **265 zonas** do cadastro oficial. A TLC publica os registros recebidos de prestadores e aponta limitações de precisão. O acesso à distribuição usada é público e segue os termos municipais. Os arquivos, seus endereços e checksums estão em `data/tlc/snapshots/`. [Distribuição oficial](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Termos de NYC](https://www.nyc.gov/main/terms-of-use) · [Políticas de dados abertos](https://cityofnewyork.github.io/opendatatsm/publicpolicies.html)

## Estrutura

`yellow_trips` é uma view DuckDB sobre os Parquet oficiais. A granularidade é o registro fornecido para uma viagem, com multiplicidade preservada. `taxi_zones` é uma view do CSV com uma linha por `LocationID`.

| Campos em `yellow_trips` | Interpretação |
|---|---|
| `tpep_pickup_datetime`, `tpep_dropoff_datetime` (timestamp) | Horários civis locais de Nova York sem fuso explícito. Mudanças de horário civil exigem cuidado. |
| `PULocationID`, `DOLocationID` (inteiro) | Códigos de embarque e desembarque ligados a `taxi_zones.LocationID`, incluindo categorias especiais do cadastro. |
| `VendorID`, `RatecodeID`, `payment_type`, `passenger_count` (inteiro) | Prestador, código tarifário, forma de pagamento e quantidade informada de passageiros. |
| `trip_distance` (real) | Distância informada em milhas. |
| `fare_amount`, `extra`, `mta_tax`, `tip_amount`, `tolls_amount`, `improvement_surcharge`, `total_amount`, `congestion_surcharge`, `Airport_fee` (real) | Valores em USD. A gorjeta reportada corresponde aos pagamentos registrados eletronicamente. |
| `store_and_fwd_flag` (texto) | Indicador de envio posterior por indisponibilidade de comunicação. |
| `filename`, `source_month` (texto) | Caminho local e mês da partição de origem. O mês declarado no arquivo pode diferir do horário de embarque de um registro. |

O cadastro inclui `Borough`, `Zone` e `service_zone` com os nomes do distrito, da zona e da classificação de serviço. O laboratório preserva datas fora do mês nominal, distâncias nulas ou não positivas, horários invertidos, valores negativos e categorias especiais. A origem de uma anomalia deve ser investigada com os metadados disponíveis. [Dicionários oficiais](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page#data-dictionaries)

## Acesso local

```python
from real_data.tlc import connect

db = connect()
db.sql("SHOW TABLES").show()
```

Execute o código no Python do ambiente do laboratório. Para fechar a sessão, use `db.close()`. A manutenção roda `uv run --offline --no-sync python -m real_data tlc validate` para conferir arquivos, cobertura mensal e vínculos com zonas. Aquisições são selecionáveis por ano e lista de meses com `tlc acquire --help`; `prepare ID_DO_SNAPSHOT` publica o conjunto aprovado.
