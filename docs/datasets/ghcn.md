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
