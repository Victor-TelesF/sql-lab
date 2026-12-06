# GHCN-Daily · estações brasileiras

O recorte da NOAA/NCEI abrange **1991-01-01 a 2020-12-31**, com limites inclusivos. Contém precipitação diária (`PRCP`) e temperaturas máxima (`TMAX`) e mínima (`TMIN`) de seis estações. O cadastro usa a grafia e as abreviações do arquivo oficial.

| Estação | Localidade | Identificador |
|---|---|---|
| SAO PAULO (AEROPORT | São Paulo, SP | `BR00E3-0520` |
| TERESINA (AEROPORTO | Teresina, PI | `BR037041370` |
| MACEIO (AEROPORTO) | Maceió, AL | `BR038983570` |
| VAL DE CANS INTL | Belém, PA | `BRM00082193` |
| VILHENA | Vilhena, RO | `BRM00083208` |
| CATARATAS INTL | Foz do Iguaçu, PR | `BRM00083827` |

## Dicionário

| Relação PostgreSQL | Grão | Campos |
|---|---|---|
| `ghcn.stations` | Uma estação por `station_id` | `name` do cadastro, `latitude` e `longitude` em graus decimais, `elevation_m` em metros, `wmo_id` como texto para preservar zeros iniciais |
| `ghcn.observations` | Uma estação, data e variável, com chave `(station_id, observed_on, element)` | `station_id` referencia o cadastro, `observed_on` é a data diária da NOAA, `value_tenths` está em décimos de milímetro ou de grau Celsius. Os campos `measurement_flag`, `quality_flag` e `source_flag` são os originais |
| `ghcn.daily` (view) | Uma estação, data e variável | Campos de `ghcn.observations` mais `value` nas unidades usuais e `unit` (`mm` ou `°C`) |
| `ghcn.dataset` | Uma publicação | `snapshot_id`, `published_at` e `manifest` com parâmetros, URLs, tamanhos, SHA-256 e estatísticas |

```mermaid
erDiagram
    STATIONS ||--|{ OBSERVATIONS : "registra"
```

Cada registro mensal de uma variável no `.dly` produz uma linha por dia civil daquele mês. `NULL` em `value_tenths` ou `value` representa a sentinela `-9999`. A tabela cobre os meses presentes no arquivo. Zero de precipitação permanece zero. Campos de sinalização em branco viram `NULL`. Para contar dias sem medição, inclua tanto as datas sem linha quanto as que têm valor nulo.

Um valor com `quality_flag` preenchido falhou em uma verificação da NOAA e fica disponível para auditoria. Neste recorte aparecem `G` (lacuna na distribuição dos valores ordenados), `O` (valor atípico climatológico) e `S` (consistência espacial). Em `measurement_flag`, `D` indica chuva somada a partir de quatro períodos de seis horas. Em `source_flag`, `I` indica a International Collection e `S` indica a Global Summary of the Day. A NOAA adverte que totais de precipitação derivados dos informes sinóticos podem divergir de medições diárias diretas. Use o calendário fornecido pela NOAA sem converter datas em instantes. [Formato e códigos oficiais](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)

## Acesso e reprodução

```bash
python3 lab.py sql
```

```sql
SELECT * FROM ghcn.stations ORDER BY station_id;
SELECT * FROM ghcn.daily ORDER BY station_id, observed_on, element LIMIT 10;
```

Para instalar uma cópia em um PostgreSQL local já iniciado:

```bash
SNAPSHOT=$(.venv/bin/python -m real_data ghcn acquire)
.venv/bin/python -m real_data ghcn prepare "$SNAPSHOT"
.venv/bin/python -m real_data ghcn validate
```

`acquire` usa HTTPS. Os outros comandos leem o snapshot local e usam o PostgreSQL do Compose. Para reproduzir a versão aceita, use o identificador da [aceitação](ghcn-acceptance.md) com seus arquivos originais em `data/ghcn/snapshots/`. O mesmo comando `prepare` atualiza uma instalação anterior e converte o cadastro do manifesto em uma relação vinculada às observações. A NOAA atualiza os arquivos de distribuição, inclusive históricos.

## Procedência e termos

Para citar o recorte, use Menne et al. (2012), *Global Historical Climatology Network–Daily, Version 3.35*, seis estações brasileiras, 1991–2020, acesso em 28 de novembro de 2026. A NOAA também pede a citação do artigo metodológico. [DOI indicado no README oficial](https://doi.org/10.7289/V5D21VHZ) · [Artigo](https://doi.org/10.1175/JTECH-D-11-00103.1)

O catálogo federal informa CC0 para o produto. A documentação de dados diários do NCEI ressalva possíveis restrições para dados internacionais trocados sob a Resolução 40 da OMM e indica uso de pesquisa e ensino. O SQL Lab mantém os arquivos e a carga brasileiros localmente para estudo. [Registro Data.gov](https://catalog.data.gov/dataset/global-historical-climatology-network-daily-ghcn-daily-version-3) · [Condições de uso do NCEI](https://www.ncei.noaa.gov/pub/data/cdo/documentation/GHCND_documentation.pdf)

[Desafios GHCN-Daily](../../challenges/real/README.md#meteorologia--ghcn-daily) · [Evidência de aceitação](ghcn-acceptance.md)

## Painel brasileiro ampliado · `ghcn_br`, 06/12/2026

O schema `ghcn_br` reúne **todas as 3.219 estações brasileiras** do GHCN-Daily com `PRCP`, `TMAX` ou `TMIN` registradas entre 1991 e 2020. A seleção usa o inventário da NOAA e fica no manifesto. O schema `ghcn` de seis estações permanece como estava e é um subconjunto exato do novo: as 177.382 linhas das seis estações coincidem nos dois.

| Medida | Resultado |
|---|---|
| Linhas | 8.735.509 em `ghcn_br.observations`, com medição em 8.317.224 e flag de qualidade em 3.728 |
| Séries estação-variável | 3.521, das quais 2 não têm nenhum valor medido no período |
| Aquisição | 3.219 arquivos `.dly` e 6 de metadados, 369 MB, 11 min 33 s |
| Carga | 83 s em uma transação. `validate` leva cerca de 60 s |
| PostgreSQL | 836 MB com índice na tabela de observações |

As tabelas e a view `daily` têm os mesmos campos do `ghcn`. As séries vazias vêm de uma lacuna do inventário, que só informa o primeiro e o último ano. A `BR001943012` aparece com `TMAX` e `TMIN` de 1974 a 2026, mas tem 13 e 21 meses nessas séries, sem valores entre 1991 e 2020. A carga registra essas séries em `empty_series` e recusa medições que não estejam no inventário.

A conferência independente comparou 47 estações, entre elas as seis originais e a `BR001943012`, com os CSVs por estação da NOAA e encontrou 188.000 linhas com conteúdo idênticas, incluindo flags. A amostra tem seleção aleatória fixa, e as outras 3.172 estações passaram apenas pela validação do módulo contra os `.dly` e o inventário. Comandos: `real_data ghcn_br acquire --start-year 1991 --end-year 2020`, `prepare` e `validate`.

**Cobertura no tempo.** A rede brasileira do GHCN-Daily é densa só no início do período. Com pelo menos 300 dias de chuva utilizável em um ano, há 2.522 estações em 1991, 2.798 em 1994, 1.286 em 1998 e 407 em 2000. Entre 2001 e 2017 nenhum ano tem mais de uma estação nessa condição, e em 2020 há oito. Das 3.219 estações, 554 têm nove anos completos (pelo menos 330 dias utilizáveis) antes de 2000 e nenhuma tem 25 anos. Temperatura é rara: só 150 estações têm `TMAX`, e as seis estações originais têm poucos meses com 20 dias medidos. Análises de tendência de longo prazo devem usar o recorte original de Belém (24 anos com 250 dias ou mais), e análises espaciais, o período de 1991 a 1997.
