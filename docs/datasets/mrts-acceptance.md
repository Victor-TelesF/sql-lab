# Aceitação do recorte MRTS

> Registro histórico. O schema `mrts` descrito aqui foi removido em 29/12/2026, e os dados estão em `mrts_full`. [Dicionário atual](mrts.md)

Em 28/11/2026, o recorte do Monthly Retail Trade and Food Services Survey foi instalado no PostgreSQL de estudo em `mrts.sales`. São **1.344 estimativas mensais** de janeiro de 2018 a dezembro de 2024, com 84 meses por combinação de categoria e condição de ajuste sazonal. As oito categorias incluem o total do varejo e sete subsetores. Os valores variam de 2.532 a 671.589 milhões de dólares correntes, sem lacunas, duplicatas ou estimativas suprimidas no recorte. [Dicionário e acesso](mrts.md) · [Avaliação inicial](mrts-avaliacao.md)

## Procedência

O snapshot `1ee7489b498041a765183685682c2e0693b9c6d11309b6e77b922dc186630fd8` foi criado às 14h31min22s de Fortaleza, 17h31min22s UTC, a partir das duas cópias oficiais do piloto. Novos downloads públicos dos dois endereços, sem chave, produziram o mesmo identificador e confirmaram os hashes das cópias locais. A carga usou as abas anuais de 2018 a 2024 do XLSX da revisão de 28/09/2026. O ZIP de 17/11/2026 fornece uma conferência independente da transformação, nos filtros de vendas mensais nacionais em milhões de dólares, sem medidas de erro, para as mesmas categorias e condições de ajuste. [Revisão anual](https://www.census.gov/retail/mrts/historic_releases.html) · [Catálogo do ZIP](https://www.census.gov/econ_datasets/)

| Arquivo oficial | Bytes | SHA-256 |
|---|---:|---|
| [benchsales26.xlsx](https://www.census.gov/retail/mrts/www/benchmark/2026/excel/benchsales26.xlsx) | 441.168 | `e1243966e8e40ea1b99ddb7158f2224ba91147bc40b7a47c2ab7b398077d8796` |
| [MRTS-mf.zip](https://www.census.gov/econ_getzippedfile/?programCode=MRTS) | 739.647 | `294c470390ede0e14856521aa642a1ca5dfcde2a874742454fd70df74482ab0f` |
| **Total** | **1.180.815** | |

Os dois arquivos e `manifest.json` estão no diretório do snapshot, fora do Git. O manifesto guarda as URLs, os tamanhos, os hashes, a edição e os parâmetros do recorte. A atribuição segue a política de dados abertos e o README do ZIP, que pede crédito ao U.S. Census Bureau e ao programa de origem e orienta a preservar a precisão. [Política de dados abertos](https://www.census.gov/about/policies/open-gov.html) · [Orientação de citação](https://www.census.gov/about/policies/citation.html)

## Validação offline

- Antes da instalação, `unshare -Urn .venv/bin/python tests/mrts_acceptance.py --snapshot ID_DO_SNAPSHOT` carregou o XLSX em um PostgreSQL descartável e comparou todas as 1.344 chaves e valores com o CSV do ZIP. O CSV foi interpretado com seus catálogos de períodos, medidas, categorias e geografia. Os dois arquivos são publicações do mesmo levantamento.
- A repetição preservou o identificador e o instante de publicação. Alterar o ZIP descartável provocou rejeição tanto na preparação do snapshot quanto na importação local. Uma falha de inserção induzida após a limpeza da tabela descartável demonstrou a reversão e preservou os dados e o manifesto anteriores. Uma edição de valores publicados foi detectada pela validação.
- A conferência do catálogo e da população dos enunciados cobre diferenças entre as condições de ajuste, passagens de novembro a janeiro, inversões de direção na comparação com o ano anterior e sequências de queda. São quatro novos enunciados, com 68 reais e 150 sintéticos no laboratório. [Desafios de sazonalidade](../../challenges/real/README.md#vendas-no-varejo--mrts)
- A instalação e o comando `validate` foram executados sem rede externa no banco de estudo. Os manifestos das oito fontes anteriormente instaladas no PostgreSQL e dos oito domínios sintéticos conservaram os mesmos hashes agregados entre as duas inspeções da publicação.
- `unshare -Urn .venv/bin/python tests/real_data_acceptance.py` passou com as 17 fontes reais e os oito domínios sintéticos. Os quatro testes unitários passaram com `.venv/bin/python -m unittest discover -s tests`.

O recorte permite comparar as estimativas nominais nacionais dessas categorias. A avaliação de 2025 encontrou 24 divergências entre as edições em meses que ficam fora da carga. O endereço do ZIP acompanha a publicação mais recente. A cópia de novembro de 2026 permanece no snapshot para repetições offline. [Comparação do piloto](mrts-avaliacao.md#conferência-offline)

## Espaço medido

Antes da instalação havia 987.963.822.080 bytes livres no checkout, 1.008.339.333.120 no volume ativo do PostgreSQL e 8.198.180.864 em `/tmp`.

| Componente | Bytes |
|---|---:|
| Snapshot, manifesto e diretórios locais com `du -sB1` | 1.200.128 |
| Tabelas e TOAST do MRTS | 98.304 |
| Índices do MRTS, incluindo índices TOAST | 139.264 |
| **Persistência incremental do recorte** | **1.437.696** |
| Persistência total após a carga, incluindo banco, `data/`, `workspace/` e `solutions/` | 4.645.090.995 |
| Pico lógico observado no diretório da reprodução descartável, com amostragem de cerca de 20 ms | 1.182.339 |
| Arquivos temporários de consulta no PostgreSQL de estudo nas inspeções anterior e posterior à publicação | 0 |
| WAL lógico do cluster de estudo nas duas inspeções, em 52 segmentos | 872.415.232 |
| Avanço do LSN de inserção do cluster durante a publicação e a validação | 578.208 |
| Backups gerados pelo lote | 0 |

O banco cresceu 237.568 bytes nessa janela, de 538.375.859 para 538.613.427. O total inclui a cópia local do piloto. O WAL e os temporários estão fora do total de persistência. Os contadores acumulados de arquivos temporários de consulta ficaram iguais antes e depois da publicação. A medição da reprodução descartável cobre o diretório local amostrado.
