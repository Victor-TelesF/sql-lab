# Open Power System Data · Mercados elétricos em 2019

O recorte usa o CSV horário do pacote **Time Series 2020-10-06**. Inclui o ano civil de 2019 em três zonas de oferta com preços na mesma moeda, carga medida e geração solar e eólica publicadas na mesma cadência. [Pacote OPSD e metadados](https://doi.org/10.25832/time_series/2020-10-06)

## Dicionário

A view DuckDB `opsd_hourly` tem uma linha por zona de oferta e início da hora de entrega. A chave é `(zone, utc_hour)`. O intervalo UTC começa em `2018-12-31 23:00Z`, inclusive, e termina em `2019-12-31 23:00Z`, exclusive.

| Campo | Tipo | Significado |
|---|---|---|
| `zone` | `VARCHAR` | `DE_LU` é Alemanha–Luxemburgo, `DK_1` é Dinamarca Ocidental e `DK_2` é Dinamarca Oriental. |
| `utc_hour` | `TIMESTAMPTZ` | Início da hora de entrega em UTC. A conexão do laboratório exibe o valor nesse fuso. |
| `local_hour` | `TIMESTAMP` | Início da hora no relógio local CET/CEST, sem fuso no tipo. Pode se repetir na volta ao horário padrão. |
| `utc_offset_minutes` | `SMALLINT` | Deslocamento local informado na origem. CET é +60 e CEST é +120 minutos com relação ao UTC. |
| `load_mw` | `DECIMAL(18,4)` | Carga elétrica efetiva da zona em MW, série `load_actual_entsoe_transparency`. |
| `solar_mw` | `DECIMAL(18,4)` | Geração solar efetiva em MW, série `solar_generation_actual`. |
| `wind_mw` | `DECIMAL(18,4)` | Geração eólica efetiva total em MW, série `wind_generation_actual`. |
| `price_eur_mwh` | `DECIMAL(18,4)` | Preço à vista do mercado para entrega no dia seguinte em EUR/MWh, série `price_day_ahead`. |

As séries se referem a zonas de oferta. Use `local_hour` para meses e dias civis e `utc_hour` para alinhar instantes e medir a continuidade. Horas com células vazias permanecem na grade com `NULL` nas medições correspondentes. Preços negativos e valores zero são observações da fonte e foram preservados. As séries de geração cobrem eólica e solar, duas partes da geração total. [Metadados do CSV](https://data.open-power-system-data.org/time_series/2020-10-06/datapackage.json) · [Unidade dos preços na ENTSO-E](https://transparencyplatform.zendesk.com/hc/en-us/articles/16647234190100-Energy-Prices-12-1-D)

## Acesso e reprodução

Na raiz do repositório, abra Python ou Jupyter no ambiente do projeto.

```python
from real_data.opsd import connect

with connect() as db:
    db.table("opsd_hourly").order("utc_hour, zone").limit(6).show()
```

O diretório `data/opsd/snapshots/<snapshot>/` preserva o CSV e os metadados originais. Para reproduzir a view a partir dos arquivos já instalados, use o identificador em `data/opsd/current`.

```bash
SNAPSHOT=$(cat data/opsd/current)
uv run --offline --no-sync python -m real_data opsd prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data opsd validate
```

Em uma instalação nova, execute `uv run --no-sync python -m real_data opsd acquire` para baixar e verificar a versão histórica antes do preparo. Os downloads são públicos e dispensam chave. Ao citar a fonte, atribua o pacote Time Series 2020-10-06 ao Open Power System Data e os dados primários à ENTSO-E Transparency Platform. [Atribuição do OPSD](https://data.open-power-system-data.org/time_series/2020-10-06/README.md) · [Termos e condições da ENTSO-E](https://transparencyplatform.zendesk.com/hc/en-us/articles/40921911218961-Legal-Terms-and-Conditions)

[Aceitação e cobertura medida](opsd-acceptance.md) · [Desafios de energia elétrica](../../challenges/real/README.md#energia-elétrica--open-power-system-data)
