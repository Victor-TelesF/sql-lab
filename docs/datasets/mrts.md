# MRTS — vendas mensais no varejo dos Estados Unidos

A revisão anual de 2026 do Monthly Retail Trade and Food Services Survey do U.S. Census Bureau fornece 1.344 estimativas nacionais no recorte do SQL Lab. São 84 meses, de janeiro de 2018 a dezembro de 2024, com o total do varejo e sete subsetores em duas condições de ajuste sazonal. [Revisão anual](https://www.census.gov/retail/mrts/historic_releases.html) · [Evidência de aceitação](mrts-acceptance.md) · [Desafios](../../challenges/real/README.md#vendas-no-varejo--mrts)

## Dicionário

`mrts.sales` contém uma linha por mês, categoria e condição de ajuste. A combinação dos três campos é a chave primária. Os quatro campos são obrigatórios.

| Campo | Tipo PostgreSQL | Significado |
|---|---|---|
| `month` | `date` | Primeiro dia do mês de referência. |
| `category_code` | `text` | Código da categoria no arquivo de séries. `44000` corresponde à linha `Retail sales, total` da planilha. |
| `seasonally_adjusted` | `boolean` | `true` para a estimativa ajustada pelo Census Bureau e `false` para a estimativa sem ajuste. |
| `sales_million_usd` | `integer` | Estimativa mensal positiva em milhões de dólares americanos correntes, com a precisão da planilha. |

| Código | Categoria |
|---|---|
| `44000` | Total do varejo, excluídos os serviços de alimentação |
| `441` | Revendedores de veículos e peças |
| `444` | Lojas de materiais de construção e artigos de jardinagem |
| `445` | Lojas de alimentos e bebidas |
| `447` | Postos de combustível |
| `448` | Lojas de roupas e acessórios |
| `452` | Lojas de mercadorias em geral |
| `454` | Varejistas sem loja física |

`mrts.dataset` registra o snapshot, seu manifesto JSON e a data de publicação no PostgreSQL. O manifesto aponta para o XLSX de carga e para o ZIP com o CSV de conferência e o README de uso. Os arquivos ficam em `data/mrts/snapshots/<id>/`.

As duas estimativas descrevem as mesmas vendas sob tratamentos distintos. A versão ajustada considera efeitos sazonais, feriados e diferenças de dias de comércio. Ambas usam dólares correntes. O total contém os sete subsetores escolhidos mais outros subsetores. A categoria de varejistas sem loja física segue a classificação do levantamento. O Census Bureau publica estimativas específicas de comércio eletrônico em uma série própria. As observações são estimativas sujeitas a revisão. [Metodologia](https://www.census.gov/retail/mrts/how_surveys_are_collected.html) · [Notas de ajuste](https://www.census.gov/retail/marts/www/timeseries.html) · [Pesquisa de comércio eletrônico](https://www.census.gov/retail/ecommerce/about_the_surveys.html)

Credite *U.S. Census Bureau, Monthly Retail Trade and Food Services Survey*, revisão anual de 28/09/2026, e informe a seleção de categorias e meses. A política de dados públicos do Census Bureau e o README dentro do ZIP orientam o reuso com atribuição e preservação da precisão dos valores. [Política de dados abertos](https://www.census.gov/about/policies/open-gov.html) · [Orientação de citação](https://www.census.gov/about/policies/citation.html)

## Acesso e reprodução

Na raiz do checkout, abra `python3 lab.py sql` com o PostgreSQL de estudo em execução e consulte `mrts.sales`. Para validar a instalação com os arquivos locais, execute `.venv/bin/python -m real_data mrts validate`.

Em outro checkout, use o leitor XLSX disponível em `uv sync --locked --extra bea`. Copie o snapshot existente para `data/mrts/snapshots/` ou importe os dois arquivos oficiais da edição fixada.

```bash
SNAPSHOT=$(.venv/bin/python -m real_data mrts acquire --from-directory data/mrts-pilot/2026-11-28)
.venv/bin/python -m real_data mrts prepare "$SNAPSHOT"
.venv/bin/python -m real_data mrts validate
```

O `acquire` sem pasta baixa os dois arquivos. Como o endereço do ZIP acompanha a publicação mais recente, depois de uma atualização use a cópia preservada do ZIP de 17/11/2026. A aquisição exige que os dois checksums coincidam com os da edição fixada. `prepare` e `validate` usam os arquivos locais. [Arquivos e checksums](mrts-acceptance.md) · [Operação das fontes reais](operations.md)
