# Aceitação do GHCN-Daily — 28 de novembro de 2026

> Registro histórico. O schema `ghcn` descrito aqui foi removido em 29/12/2026, e os dados estão em `ghcn_br`. [Dicionário atual](ghcn.md)

O recorte instalado no PostgreSQL 17.12 contém **177.382 linhas diárias** de seis estações brasileiras entre 1991 e 2020. São 91.704 medições, das quais 36 têm sinalizador de qualidade. As outras 85.678 linhas representam dias com sentinela de ausência em meses presentes nos arquivos. O calendário completo de seis estações e três variáveis teria 197.244 posições. As 19.862 posições restantes pertencem a meses ausentes. [Dicionário e termos](ghcn.md)

## Origem e seleção

O piloto usou o [inventário oficial](https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-inventory.txt) e o código de país `BR`. Vinte estações tinham registros de início e fim que abrangiam 1991–2020 para as três variáveis. A leitura diária de doze candidatas, incluindo duas escolhidas pelo nome fora desse primeiro filtro, comparou a cobertura em diferentes janelas. Fortaleza e Manaus tiveram cobertura escassa nos arquivos examinados. O recorte final cobre localidades do Norte, Nordeste, Sudeste e Sul com diferentes graus de cobertura. A seleção é intencional e adequada aos exercícios do laboratório. Médias obtidas nesse painel dependem dos dias observados e da procedência, predominantemente sinótica.

Cada estação e variável tem 10.958 datas possíveis no calendário. A cobertura abaixo conta medições sem sinalizador de qualidade.

| Estação | Precipitação | Temperatura máxima | Temperatura mínima |
|---|---:|---:|---:|
| São Paulo | 7.024 | 3.554 | 4.641 |
| Teresina | 5.850 | 4.059 | 5.672 |
| Maceió | 6.718 | 3.990 | 6.005 |
| Val de Cans, Belém | 8.059 | 4.059 | 5.533 |
| Vilhena | 4.625 | 1.592 | 5.904 |
| Cataratas, Foz do Iguaçu | 6.420 | 3.395 | 4.568 |

O HTTPS respondeu sem credenciais. A aquisição do snapshot começou às 10:45:12 UTC de 28 de novembro. O arquivo de versão anunciou `3.35-upd-2026112518`, a partir do reprocessamento `3.35-por-2026112023`. Os dois formatos são publicados em horários diferentes. A concordância foi verificada no recorte escolhido. [Distribuição primária](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/) · [Distribuição CSV](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_station/)

O snapshot aceito é `9ea97bd6ba8ef319715a1be4496235f6e98337eac476e019ae76ff00ba5e17e4`. Seu `manifest.json` registra os parâmetros, o SHA-256, o tamanho, a URL e o `Last-Modified` de cada entrada. O manifesto também pode ser consultado em `ghcn.dataset`. Por exemplo, o SHA-256 do inventário é `38e12232b249abb2448f562fd3d6c471ffb74048519ec67f826cbb1ad751f4af` e o do arquivo diário de São Paulo é `23ede7f591363c5899262e96079fc1bcfffc5a7ac46bcade6e6ee0dca0711961`.

## Espaço medido

| Componente persistente | Bytes |
|---|---:|
| Seis arquivos `.dly` de largura fixa | 3.835.080 |
| Seis CSV compactados de referência | 1.235.074 |
| Cadastro, inventário, países, versão e documentação | 47.883.734 |
| Manifesto local | 6.605 |
| PostgreSQL, observações e publicação | 17.129.472 |
| **Total** | **70.089.965** |

O índice da chave primária ocupa 7.020.544 bytes, já incluídos na medida do PostgreSQL. Antes do piloto havia 921 GiB disponíveis no sistema de arquivos do projeto. Em um banco descartável, a primeira publicação avançou o WAL em 30.278.880 bytes. A tabela temporária de uma carga isolada ocupou 10.485.760 bytes. O fluxo de entrada do `COPY` e seus comandos tinham 7.035.904 bytes e foram enviados ao PostgreSQL pela entrada padrão. A medição de cada componente foi feita separadamente. O espaço de backup do lote foi de 0 bytes.

## Validação independente

A suíte comparou os valores e os três sinalizadores das 91.704 medições com o CSV oficial por estação. Ela também conferiu os dias dos meses de origem, incluindo ano bissexto, o vínculo com o cadastro e as unidades no PostgreSQL. Entre os requisitos para os desafios, confirmou meses elegíveis em todas as posições do calendário sazonal para São Paulo e Belém, datas em comum para as amplitudes e influência do controle de qualidade nos extremos de Vilhena. [Testes de aceitação](../../tests/real_data_acceptance.py) · [Desafios](../../challenges/real/README.md#meteorologia--ghcn-daily)

Em um volume descartável, a carga foi reproduzida pelos arquivos locais e uma reexecução preservou o instante da publicação. Uma falha provocada durante a inserção de um novo snapshot reverteu a troca e preservou o manifesto e os dados publicados.

A suíte integrada passou com `unshare -Urn .venv/bin/python tests/real_data_acceptance.py`, cobrindo as nove fontes reais instaladas e a integridade dos oito domínios sintéticos do banco de estudo. Os quatro testes unitários passaram. Os índices conferiram 150 desafios sintéticos e 36 reais. [Comandos de operação](operations.md#verificar-as-fontes-instaladas)
