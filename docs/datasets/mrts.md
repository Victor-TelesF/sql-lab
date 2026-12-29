# MRTS — vendas mensais no varejo dos Estados Unidos

O schema `mrts_full` traz as estimativas nacionais do Monthly Retail Trade and Food Services Survey, do U.S. Census Bureau, na revisão anual de 2026: 64 categorias, de janeiro de 1992 a agosto de 2026, com e sem ajuste sazonal. [Revisão anual](https://www.census.gov/retail/mrts/historic_releases.html) · [Desafios](../../challenges/real/README.md#vendas-no-varejo--mrts) · [Códigos das categorias em português](../dicionario-consolidado.md#categorias-do-mrts)

## Dicionário

| Medida | Resultado |
|---|---|
| Linhas | 42.432 em `mrts_full.sales`, das quais 41.252 com valor publicado |
| Período | 416 meses |
| Categorias | 64 sem ajuste sazonal e 38 também com ajuste |
| Espaço | 4,2 MB no PostgreSQL e 0,5 MB em `data/mrts_full/` |

`mrts_full.categories` tem uma linha por categoria.

| Campo | Tipo PostgreSQL | Significado |
|---|---|---|
| `category_code` | `text` | Chave primária. Segue o código do arquivo de séries do Census Bureau. |
| `naics_codes` | `text` | Código ou códigos NAICS impressos na planilha. Nulo nos sete totais e agregados que não têm código. |
| `name` | `text` | Nome publicado, em inglês. |

`mrts_full.sales` tem uma linha por mês, categoria e condição de ajuste, que formam a chave primária.

| Campo | Tipo PostgreSQL | Significado |
|---|---|---|
| `month` | `date` | Primeiro dia do mês de referência. |
| `category_code` | `text` | Categoria, com referência a `mrts_full.categories`. |
| `seasonally_adjusted` | `boolean` | `true` com ajuste sazonal e `false` sem ajuste. |
| `sales_million_usd` | `integer` | Vendas estimadas, em milhões de dólares correntes. Nulo quando a célula não tem valor publicado. |
| `missing_mark` | `text` | Marca da planilha quando não há valor. Nulo quando há. |
| `release_stage` | `text` | `revised` até junho de 2026, `preliminary` em julho e `advance` em agosto de 2026. |

| Marca | Linhas | Sentido |
|---|---:|---|
| `S` | 692 | Suprimido por não atender ao padrão de publicação, como variação amostral acima de 30%. Aparece a partir de 2017. |
| `NA` | 432 | Não disponível. São quatro categorias sem valores de 1992 a 2000. |
| `*` | 56 | Sem valor em agosto de 2026. A planilha não traz legenda para esta marca. |

**Cuidados.** As categorias se sobrepõem: os totais contêm os subsetores, e um código curto contém os que começam por ele. Vendas da mesma categoria aparecem duas vezes quando há versão ajustada. As lojas de roupa masculina (`44811`) têm 65 meses suprimidos em cada versão, entre outubro de 2020 e julho de 2026. As estimativas são nominais, e a edição atual cobre só empresas com empregados, em toda a série.

As duas estimativas descrevem as mesmas vendas sob tratamentos distintos. A versão ajustada considera efeitos sazonais, feriados e diferenças de dias de comércio. Ambas usam dólares correntes. A categoria de varejistas sem loja física segue a classificação do levantamento. O Census Bureau publica estimativas específicas de comércio eletrônico em uma série própria. As observações são estimativas sujeitas a revisão. [Metodologia](https://www.census.gov/retail/mrts/how_surveys_are_collected.html) · [Notas de ajuste](https://www.census.gov/retail/marts/www/timeseries.html) · [Pesquisa de comércio eletrônico](https://www.census.gov/retail/ecommerce/about_the_surveys.html)

Credite *U.S. Census Bureau, Monthly Retail Trade and Food Services Survey*, revisão anual de 28/09/2026, e informe a seleção de categorias e meses. A política de dados públicos do Census Bureau e o README dentro do ZIP orientam o reuso com atribuição e preservação da precisão dos valores. [Política de dados abertos](https://www.census.gov/about/policies/open-gov.html) · [Orientação de citação](https://www.census.gov/about/policies/citation.html)

`mrts_full.dataset` registra o snapshot, seu manifesto JSON e a data de publicação.

## Recorte dos desafios

MR01 a MR04 e PB03 usam oito categorias de 2018 a 2024, sem valores suprimidos: `44000` (total do varejo, sem serviços de alimentação), `441` (veículos e peças), `444` (construção e jardinagem), `445` (alimentos e bebidas), `447` (postos de combustível), `448` (roupas e acessórios), `452` (mercadorias em geral) e `454` (varejistas sem loja física). São 1.344 linhas.

Esse recorte ficava em um schema próprio, `mrts`, removido em 29/12/2026 depois que as 1.344 linhas foram conferidas como idênticas às de `mrts_full`. Os registros da época continuam na [avaliação](mrts-avaliacao.md) e na [aceitação](mrts-acceptance.md).

## Acesso e reprodução

`tests/mrts_full_acceptance.py` compara a carga com o CSV do ZIP oficial de 17/11/2026. De janeiro de 1992 a junho de 2026, os valores sem ajuste e as supressões coincidem em todas as séries. Nas séries ajustadas, a única diferença nesse período está em 100 valores de agosto a outubro de 2025, que o Census Bureau revisou entre as duas edições. Julho e agosto de 2026 também mudaram, como se espera de meses preliminares. O teste em banco descartável cobriu repetição da carga, reversão de falha e detecção de valor alterado.

```bash
SNAPSHOT=$(.venv/bin/python -m real_data mrts_full acquire)
.venv/bin/python -m real_data mrts_full prepare "$SNAPSHOT"
.venv/bin/python -m real_data mrts_full validate
```

O leitor da planilha vem de `uv sync --locked --extra bea`. O `acquire` baixa só a planilha, cujo endereço é próprio da revisão de 2026, e confere o checksum. Com `--from-directory PASTA`, usa uma cópia local. O teste depende também do ZIP de 17/11/2026, guardado em `data/mrts/snapshots/`: o endereço dele já serve edições mais novas, então conserve essa pasta. [Operação das fontes reais](operations.md)
