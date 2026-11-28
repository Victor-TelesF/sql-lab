# PIB real trimestral · Bureau of Economic Analysis

O recorte contém estimativas do PIB real dos Estados Unidos do primeiro trimestre de 2023 ao quarto trimestre de 2024. Para cada um dos oito trimestres, inclui as divulgações inicial, segunda e terceira, de 27/04/2023 a 27/03/2025. Cada divulgação conserva as estimativas publicadas para aquele trimestre e para os trimestres anteriores dentro do recorte. São 108 observações em 24 datas de divulgação. [Arquivo NIPA](https://apps.bea.gov/histdatacore/histChildLevels.html?HMI=7&oldDiv=National%20Accounts) · [Arquivo dos comunicados](https://www.bea.gov/news/archive?created_1=All&field_related_product_target_id=451&title=)

## Dicionário

`bea.releases` guarda uma linha por data de divulgação (`released_on`) e uma divulgação por trimestre motivador e etapa da estimativa. `bea.gdp` guarda uma linha por divulgação e trimestre observado (`released_on, observed_quarter`). Cada observação referencia sua divulgação e só pode pertencer ao trimestre motivador ou a um anterior. `bea.dataset` registra o manifesto com parâmetros, URLs, tamanhos e SHA-256 de cada arquivo local.

```mermaid
erDiagram
    RELEASES ||--|{ GDP : "publica estimativas trimestrais"
```

| Campo | Significado |
|---|---|
| **Em `bea.releases`** | |
| `released_on` | Data civil da divulgação, conferida com o cabeçalho da planilha NIPA e a data do comunicado. |
| `release_quarter` | Primeiro dia do trimestre que motivou a divulgação. |
| `estimate` | Etapa da divulgação para o trimestre que a motivou. `advance`, `second` ou `third`. |
| `historical_update` | `comprehensive` na revisão abrangente de 28/09/2023, `annual` na atualização anual de 26/09/2024. Nulo nas demais datas do recorte. |
| `reference_year` | Ano de referência do nível em dólares encadeados. É 2012 nas cinco primeiras divulgações e 2017 a partir de 28/09/2023. |
| `announcement_url` | Endereço do comunicado oficial associado à divulgação. |
| **Em `bea.gdp`** | |
| `released_on` | Referência obrigatória à divulgação. |
| `observed_quarter` | Primeiro dia do trimestre a que o nível e a taxa se referem. |
| `real_gdp_million` | Nível do PIB real em milhões de dólares encadeados do ano de referência, com ajuste sazonal e a taxa anual. Linha `A191RX` da tabela NIPA 1.1.6 trimestral. |
| `annualized_growth_pct` | Variação percentual do PIB real ante o trimestre anterior, anualizada e com ajuste sazonal. Linha `A191RL` da tabela NIPA 1.1.1 trimestral, com uma casa decimal conforme a divulgação. |

Compare níveis monetários somente entre observações com o mesmo ano de referência. Uma mudança de referência altera a escala dos níveis. A atualização abrangente de 2023 também incorporou dados e métodos revisados, que podem alterar as taxas publicadas. A terceira estimativa encerra a sequência inicial de três publicações. Atualizações posteriores podem reestimar períodos anteriores. As datas são suficientes para reconstruir o retrato disponível ao fim de um dia dentro da janela. A base contém o PIB real agregado, com histórico de 2023–2024 e corte em 27/03/2025. [Revisão abrangente de 2023](https://apps.bea.gov/scb/issues/2023/11-november/1123-nea-comprehensive-update.htm) · [Atualização anual de 2024](https://www.bea.gov/information-updates-national-economic-accounts-2024)

## Acesso e reprodução

Abra o cliente com `python3 lab.py sql`. Exemplo para conferir o intervalo disponível.

```sql
SELECT min(released_on), max(released_on), count(*) FROM bea.releases;
```

Em uma instalação nova, suba o PostgreSQL do laboratório e prepare o ambiente Python. Somente a aquisição consulta o BEA. Se já tiver o snapshot em `data/bea/snapshots/`, use seu identificador no comando `prepare`. Para atualizar uma instalação anterior, use o identificador já publicado. A conversão é transacional e preserva o instante de publicação.

```bash
uv sync --locked --inexact --extra bea
SNAPSHOT=$(uv run --no-sync python -m real_data bea acquire)
uv run --offline --no-sync python -m real_data bea prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data bea validate
```

Os dados são do U.S. Bureau of Economic Analysis. Os arquivos oficiais e os manifestos ficam em `data/`, ignorado pelo Git. [Termos de reprodução](https://www.bea.gov/help/faq/147) · [Evidência e cobertura](bea-acceptance.md)
