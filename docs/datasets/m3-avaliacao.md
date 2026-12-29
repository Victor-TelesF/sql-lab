# M3 — avaliação de pedidos, embarques e estoques industriais

> Registro histórico da avaliação do recorte de 2018 a 2025. Os arquivos são os mesmos da carga atual, que traz todas as séries. [Dicionário atual](m3.md)

Piloto de 28/11/2026. O recorte nacional de janeiro de 2018 a dezembro de 2025 está apto para aquisição em PostgreSQL. Os três XLSX históricos e o ZIP do U.S. Census Bureau coincidiram em todas as 4.608 observações. A comparação com dois relatórios oficiais de 2025 confirmou as revisões que explicam as diferenças de março de 2025. [Séries históricas do M3](https://www.census.gov/manufacturing/m3/historical/timeseries.html) · [Catálogo de downloads](https://www.census.gov/econ_datasets/)

## Recorte proposto

O painel cobre 96 meses completos para cada combinação de categoria, medida e condição de ajuste sazonal, com 576 observações por ano. O recorte inclui dois anos civis anteriores a 2020 e permite comparar mudanças entre os subsetores selecionados. As categorias seguem a classificação do M3 com base no NAICS 2017. O total da indústria inclui bens duráveis e não duráveis. Os cinco subsetores selecionados integram os duráveis, que também abrangem outros subsetores. [Identificadores e composição das categorias](https://www.census.gov/manufacturing/m3/historical_data/naicshist.pdf) · [Revisão de referência de 2025](https://www.census.gov/manufacturing/m3/bench/pdf/text.pdf)

| Código | Categoria |
|---|---|
| `MTM` | Total da indústria de transformação |
| `MDM` | Bens duráveis |
| `MNM` | Bens não duráveis |
| `31S` | Metais primários |
| `32S` | Produtos de metal fabricados |
| `33S` | Máquinas |
| `34S` | Computadores e produtos eletrônicos |
| `36S` | Equipamentos de transporte |

As três medidas são publicadas em milhões de dólares correntes. Embarques (`VS`) e novos pedidos líquidos de cancelamentos (`NO`) se referem ao movimento durante o mês. Estoques totais (`TI`) correspondem ao saldo no fim do mês. O ajuste sazonal considera efeitos de calendário conforme a série. As duas versões são nominais. O painel de empresas do M3 é não probabilístico e as estimativas estão sujeitas a revisão. [Definições](https://www.census.gov/manufacturing/m3/definitions/index.html) · [Metodologia](https://www.census.gov/manufacturing/m3/Web_Methodology.pdf)

As estimativas de novos pedidos excluem a indústria de semicondutores. No agregado de bens não duráveis, os 192 pares de novos pedidos e embarques têm o mesmo valor nos 96 meses e nas duas condições de ajuste. Esse agregado oferece uma única trajetória para as duas medidas nesse recorte. [Notas e tabelas da revisão](https://www.census.gov/manufacturing/m3/bench/pdf/text.pdf)

## Acesso, edição e reuso

Os seis arquivos retornaram HTTP 200 sem credenciais. O ZIP do relatório completo tem edição de 03/11/2026, registrada na seção `DATA UPDATED ON` do CSV como `Tuesday, 03-Nov-26 09:05:43 EST`. Os metadados internos dos três XLSX registram 30/10/2026. Os endereços do ZIP e dos XLSX são móveis. A consulta de teste da API M3 para `US`, `MTM`, `VS`, `2024-12` e `seasonally_adj=yes` devolveu HTML `Missing Key` com HTTP 200. Os downloads em arquivo permitem repetir a aquisição sem chave. [Catálogo oficial de ZIPs](https://www.census.gov/econ_datasets/) · [Exemplo oficial da API M3](https://api.census.gov/data/timeseries/eits/m3/examples.html)

| Arquivo oficial | Uso | Bytes | SHA-256 |
|---|---|---:|---|
| [M3-mf.zip](https://www.census.gov/econ_getzippedfile/?programCode=M3) | Fonte proposta para a carga | 2.574.176 | `22d0c6427fb272a7a983455c44bbadce104777d412e2b45cc64f87b010e36dc3` |
| [naicsvsp.xlsx](https://www.census.gov/manufacturing/m3/prel/historical_data/histshts/naics/naicsvsp.xlsx) | Conferência de embarques | 550.966 | `3def8287679beb0a885076627be6a977d87639e3ab1f553d9167a8401099ad72` |
| [naicsnop.xlsx](https://www.census.gov/manufacturing/m3/prel/historical_data/histshts/naics/naicsnop.xlsx) | Conferência de novos pedidos | 341.763 | `add1040943e406f8ae11ed1f6e70ed23a347cd34f17dffcd560140e8755c4f38` |
| [naicsinvp.xlsx](https://www.census.gov/manufacturing/m3/prel/historical_data/histshts/naics/naicsinvp.xlsx) | Conferência de estoques totais | 974.835 | `8ec724a4c0bc3781b6dbc2617d2bfacead8d931b4d37e92bca0d06a7fbabaf06` |
| [Revisão de 16/05/2025](https://www.census.gov/manufacturing/m3/bench/pdf/text.pdf) | Comparação com a publicação de referência | 4.058.227 | `09798f055b60e18d0174107c7d3961b32f95c7ba23fd61433a9da221eb340ec1` |
| [Relatório de abril de 2025](https://www.census.gov/manufacturing/m3/historical_data/pressreleases/prel/2025/apr25prel.pdf) | Conferência das revisões de março | 361.376 | `b5296708a41ae9ed4bd5ae25dd225ec2a10bd89eee81ffed76bfe95e75eff30d` |

A política de dados abertos do Census Bureau permite usar e reutilizar os dados públicos. O README dentro do ZIP exige atribuição ao *U.S. Census Bureau, Manufacturers’ Shipments, Inventories, and Orders (M3) Survey* e orienta a preservar a precisão dos valores. A atribuição deve identificar também a edição utilizada. [Política de dados abertos](https://www.census.gov/about/policies/open-gov.html) · [Orientação de citação](https://www.census.gov/about/policies/citation.html)

## Conferência offline

No CSV do ZIP, a conferência resolveu os índices pelos catálogos internos e selecionou `geo_code=US`, `dt_code` em `VS`, `NO` e `TI`, `dt_unit=MLN$` e `is_adj` igual a `0` (sem ajuste) ou `1` (com ajuste). Nos XLSX, a primeira letra do identificador é `U` (sem ajuste) ou `A` (com ajuste), seguida pelo código da categoria e pelo código da medida. Depois do identificador e do ano, vêm os doze meses em ordem. O filtro de estoques reteve a medida total `TI`. [Leiaute histórico do M3](https://www.census.gov/manufacturing/m3/historical_data/naicshist.pdf)

As 4.608 chaves e valores coincidiram no ZIP e nos XLSX. Cada medida tinha 1.536 valores inteiros publicados, com cobertura completa e sem chaves duplicadas ou valores suprimidos no recorte. Os valores vão de 14.409 a 636.267 milhões para embarques, de 13.473 a 650.518 milhões para novos pedidos e de 31.829 a 952.566 milhões para estoques.

As tabelas 1, 2 e 4 da revisão de 16/05/2025 forneceram 168 comparações para as mesmas categorias e medidas. As 120 coincidências cobrem janeiro e fevereiro de 2025 nos dois ajustes e março de 2024 sem ajuste. As 48 diferenças abrangem março de 2025 nos dois ajustes. As tabelas 1, 2 e 4 do relatório de abril, publicado em 03/06/2025, trouxeram os 48 valores de março já revisados, todos iguais aos da edição de 03/11/2026. Por exemplo, o total ajustado de novos pedidos de março passou de 617.861 milhões em maio para 617.418 milhões em junho e manteve esse valor em novembro. A cobertura mensal do painel fica vinculada à edição selecionada. [Revisão de maio](https://www.census.gov/manufacturing/m3/bench/pdf/text.pdf) · [Relatório de abril](https://www.census.gov/manufacturing/m3/historical_data/pressreleases/prel/2025/apr25prel.pdf)

Os arquivos e o script de conferência estão em `data/m3-pilot/2026-11-28/`, diretório local ignorado pelo Git. O script confere os seis hashes antes de ler os arquivos. A reprodução abaixo usa o cache temporário já preparado e isola a rede durante a execução.

```bash
unshare -Urn env LC_ALL=C UV_CACHE_DIR=/tmp/sql-lab-m3-uv-cache \
  uv run --offline --no-project --with pypdf==7.2.0 --with python-calamine==0.10.0 \
  python data/m3-pilot/2026-11-28/check.py
```

## Espaço e aquisição

Os seis downloads somam 8.861.343 bytes. O ZIP contém um CSV de 11.580.666 bytes e um README de 9.180 bytes, ambos lidos sem extração em disco. O diretório do piloto ocupa 8.884.224 bytes alocados, incluindo o script. O cache temporário do verificador ocupa 10.215.424 bytes. Na medição do piloto havia 987.872.178.176 bytes livres no volume do checkout e 8.344.727.552 bytes em `/tmp`. Os dados e índices no PostgreSQL, o WAL, os backups e o espaço temporário da carga serão medidos na instalação.

O lote de instalação deve preservar a edição de 03/11/2026 e usar os XLSX locais para validação independente do recorte carregado. Acompanham a entrega o dicionário, os desafios e a aceitação em banco descartável. O catálogo registra 17 fontes instaladas e 218 desafios ao término deste piloto. [Ponto de retomada](../proximas-etapas.md)
