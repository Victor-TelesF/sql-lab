# MRTS — avaliação de vendas mensais no varejo

> Registro histórico. O schema `mrts` descrito aqui foi removido em 29/12/2026, e os dados estão em `mrts_full`. [Dicionário atual](mrts.md)

Piloto de 28/11/2026. A revisão anual de 2026 do U.S. Census Bureau e o ZIP de séries de novembro de 2026 publicaram os mesmos valores para as 1.344 observações de janeiro de 2018 a dezembro de 2024. O recorte está apto para aquisição em PostgreSQL em um lote posterior. [Revisão anual do MRTS](https://www.census.gov/retail/mrts/historic_releases.html) · [Catálogo oficial de séries](https://www.census.gov/econ_datasets/)

## Recorte proposto

O painel cobre o total nacional de varejo e sete subsetores, com uma observação por mês, categoria e condição de ajuste sazonal. A medida é a estimativa de vendas mensais em milhões de dólares correntes. As duas versões são publicadas pelo Census Bureau. A versão ajustada trata sazonalidade, feriados e diferenças de dias de comércio. Ambas são nominais. As estimativas incluem estabelecimentos de empresas com empregados remunerados e estão sujeitas a revisão. [Metodologia do MRTS](https://www.census.gov/retail/mrts/how_surveys_are_collected.html) · [Notas de ajuste sazonal](https://www.census.gov/retail/marts/www/timeseries.html)

| Código no ZIP | Categoria |
|---|---|
| `44000` | Total do varejo, excluídos os serviços de alimentação |
| `441` | Revendedores de veículos e peças |
| `444` | Lojas de materiais de construção e artigos de jardinagem |
| `445` | Lojas de alimentos e bebidas |
| `447` | Postos de combustível |
| `448` | Lojas de roupas e acessórios |
| `452` | Lojas de mercadorias em geral |
| `454` | Varejistas sem loja física |

O total do varejo já inclui os subsetores selecionados e abrange outros subsetores. A categoria de varejistas sem loja segue a classificação da fonte, e o MRTS publica estimativas próprias para o comércio eletrônico. O painel oferece 84 meses por combinação de categoria e ajuste, incluindo dois anos civis anteriores a 2020. A revisão anual aplicou a referência do Annual Integrated Economic Survey (AIES) aos anos de 2018 a 2024 para as categorias detalhadas. [Introdução à revisão de 2026](https://www.census.gov/retail/mrts/www/benchmark/2026/pdf/Introduction.pdf) · [Pesquisa de comércio eletrônico do Census Bureau](https://www.census.gov/retail/ecommerce/about_the_surveys.html)

## Acesso, procedência e condições de uso

Os dois downloads oficiais retornaram HTTP 200 sem credenciais. O XLSX pertence à revisão anual publicada em 28/09/2026. O ZIP é um endereço móvel e identifica a atualização de 17/11/2026 no próprio CSV. A consulta de teste da API MRTS para `448`, `SM`, `2024-12`, `seasonally_adj=yes` e `for=us:*` retornou a página HTML `Missing Key` com HTTP 200. Os arquivos públicos permitem a aquisição sem cadastro. [Revisão de 2026](https://www.census.gov/retail/mrts/historic_releases.html) · [Publicação de novembro](https://www.census.gov/retail/sales.html?os=vb) · [Requisito de chave da API](https://www.census.gov/library/video/2026/adrm/requesting-a-census-data-api-key.html)

| Arquivo oficial | Uso | Bytes | SHA-256 |
|---|---|---:|---|
| [benchsales26.xlsx](https://www.census.gov/retail/mrts/www/benchmark/2026/excel/benchsales26.xlsx) | Fonte proposta para aquisição | 441.168 | `e1243966e8e40ea1b99ddb7158f2224ba91147bc40b7a47c2ab7b398077d8796` |
| [MRTS-mf.zip](https://www.census.gov/econ_getzippedfile/?programCode=MRTS) | Conferência dos valores via CSV | 739.647 | `294c470390ede0e14856521aa642a1ca5dfcde2a874742454fd70df74482ab0f` |

O Census Bureau publica seus dados públicos para livre uso e reutilização. O README interno do ZIP exige atribuição ao U.S. Census Bureau e ao programa de origem e orienta a preservar a precisão dos valores. Creditar o *U.S. Census Bureau, Monthly Retail Trade and Food Services Survey* e identificar a edição usada nas análises do SQL Lab. As condições específicas da API são relevantes para integrações que usem esse canal. [Política de dados abertos](https://www.census.gov/about/policies/open-gov.html) · [Orientação de citação](https://www.census.gov/about/policies/citation.html) · [Termos da API](https://www.census.gov/data/developers/about/terms-of-service.html)

## Conferência offline

No XLSX, foram lidas as abas anuais de 2018 a 2025, os doze meses e os dois blocos `NOT ADJUSTED` e `ADJUSTED(2)`. A linha `Retail sales, total`, sem código na planilha, corresponde a `44000` no ZIP. Para conferir os valores, foram resolvidos os catálogos internos do CSV e selecionados `geo_code=US`, `dt_code=SM`, `dt_unit=MLN$`, `et_idx=0` e `is_adj` igual a `0` (sem ajuste) ou `1` (com ajuste). Foram mantidas as oito categorias da tabela.

Cada arquivo continha as 1.536 combinações esperadas de 2018 a 2025, com 192 observações por ano e sem duplicatas, lacunas ou valores suprimidos. Entre 2018 e 2024, todas as 1.344 chaves e valores coincidiram. Os valores desse intervalo vão de 2.532 a 671.589 milhões de dólares. A conferência compara dois formatos e duas publicações oficiais do mesmo levantamento.

Em 2025, 168 das 192 combinações coincidiram. As 24 diferenças atingiram todas as oito séries ajustadas de agosto, setembro e outubro. Por exemplo, em setembro de 2025 o total ajustado do varejo foi de 614.439 milhões no XLSX e de 613.777 milhões no ZIP. A revisão anual documenta que os fatores de ajuste podem mudar. A causa específica dessas diferenças ficou sem confirmação. O recorte proposto termina em 2024, com os mesmos valores nas duas publicações. [Introdução à revisão de 2026](https://www.census.gov/retail/mrts/www/benchmark/2026/pdf/Introduction.pdf)

Os arquivos e o script de conferência estão em `data/mrts-pilot/2026-11-28/`, sob a regra local de exclusão de `data/` do Git. A partir da raiz do repositório, a conferência pode ser repetida com o `python-calamine` já disponível no ambiente do BEA.

```bash
unshare -Urn .venv/bin/python data/mrts-pilot/2026-11-28/check.py
```

## Espaço e aquisição

Os dois downloads somaram 1.180.815 bytes. O ZIP contém um CSV de 4.007.999 bytes e um README de 9.180 bytes, lidos sem extração em disco. O diretório local do piloto usa 1.196.032 bytes alocados, incluindo o script e o diretório. Havia 987.964.563.456 bytes livres no volume do checkout e 8.198.209.536 bytes em `/tmp` na medição final do piloto. A ocupação no PostgreSQL, os índices, o WAL, os backups e o espaço temporário da carga serão medidos durante a aquisição.

O piloto encerrou com 16 fontes instaladas e 214 desafios. O lote de aquisição preservou a edição fixa do XLSX e o ZIP de novembro e instalou o recorte no PostgreSQL. [Aceitação e espaço medido](mrts-acceptance.md) · [Ponto de retomada](../proximas-etapas.md)
