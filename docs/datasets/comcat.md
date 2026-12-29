# ComCat · Catálogo sísmico global

O USGS reúne parâmetros de redes contribuintes no ANSS ComCat. O schema `comcat_full` guarda o evento preferencial de cada identificador, do tipo sismo e de todas as magnitudes, com instante de origem entre 2010-01-01 inclusive e 2025-01-01 exclusivo, em UTC. São **2.146.064 eventos**. A API é pública. Credite o USGS e as redes contribuintes conforme indicado na procedência. [Documentação do catálogo](https://www.usgs.gov/programs/earthquake-hazards/anss-comprehensive-earthquake-catalog-comcat-documentation) · [API FDSN](https://earthquake.usgs.gov/fdsnws/event/1/) · [Política do USGS](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)

## Estrutura

`comcat_full.events` tem uma linha por evento preferencial. `comcat_full.dataset` guarda o manifesto da carga, a data de publicação e o identificador do snapshot. Os CSVs e seus checksums estão em `data/comcat_full/snapshots/`.

| Campos em `events` | Interpretação |
|---|---|
| `event_id` (texto), `origin_at` e `updated_at` (instante com fuso) | Identificador preferencial, origem estimada e última atualização reportada. A API registra instantes em UTC. |
| `latitude`, `longitude`, `depth_km` (reais) | Coordenadas geográficas em graus decimais e profundidade em quilômetros. A rede estima a profundidade e pode usar referências distintas. |
| `magnitude` (decimal), `magnitude_type` (texto) | Magnitude preferencial e escala declarada pela fonte. A mistura de escalas e a cobertura regional limitam comparações. |
| `station_count`, `magnitude_station_count` (inteiros) | Quantidades de estações usadas para localização e magnitude. |
| `azimuth_gap_deg`, `nearest_station_deg`, `residual_rms_s` (reais) | Lacuna azimutal em graus, distância angular até a estação mais próxima e resíduo em segundos. |
| `horizontal_error_km`, `depth_error_km`, `magnitude_error` (reais) | Indicadores de incerteza horizontal, de profundidade e da magnitude reportada. |
| `network`, `location_source`, `magnitude_source`, `status`, `place`, `event_type` (texto) | Redes, estado da revisão, descrição aproximada e tipo catalogado. |

Campos que chegam vazios ficam nulos. O snapshot registra o estado encontrado na extração e conserva os tempos de revisão disponíveis. A latência até a última atualização inclui revisões posteriores e efeitos da manutenção das redes.

| Medida | Resultado |
|---|---|
| Eventos | 2.146.064, sem identificador repetido |
| Sem magnitude | 7.669 |
| Magnitude 4,5 ou mais | 112.483 |
| Magnitude abaixo de 2,5 | 1.740.403 |
| Estado | 1.908.992 `reviewed`, 237.060 `automatic` e 12 `manual` |
| Aquisição | 187 CSVs, 397 MB |
| PostgreSQL | 630 MB com índices, carga em 40 s |

## Cuidados

Os dados ficam como o USGS os publica, inclusive os estranhos.

- Há 80.174 magnitudes negativas. Valores pouco abaixo de zero são normais em microssismos, mas 368 eventos têm magnitude de -5 ou menos, concentrados em -9,99, -9 e -5. Esses valores repetidos parecem marcar ausência; a origem não confirma isso no arquivo.
- A quantidade de sismos pequenos depende da rede de cada região e de quando ela melhorou. O catálogo registra muito mais eventos fracos nos Estados Unidos do que no resto do mundo, então contagens sem limite de magnitude não comparam sismicidade entre regiões ou anos.
- Doze eventos têm a última atualização anterior à origem.
- `station_count` falta em 701.205 eventos e `azimuth_gap_deg` em 533.768.

## Recorte dos desafios

SC01 a SC04 e PB07 usam os sismos de magnitude 4,5 ou mais de 2020 a 2024. São 37.273 eventos, com magnitudes de 4,5 a 8,2. AM11 e AM15 usam eventos de 2024.

Esse recorte ficava em um schema próprio, `comcat`, com 37.274 eventos, removido em 29/12/2026. Os 37.273 em comum tinham os mesmos instante, posição, magnitude e local. O outro, `ak020dgx8guc`, é o mesmo sismo do Alasca de 19/10/2020 que continua como `us6000c9lf`; o USGS retirou a cópia.

## Operação

`python3 lab.py sql` abre o banco preparado. As contagens dos 15 anos coincidem com as que a API informou em consultas separadas. `tests/comcat_full_acceptance.py` compara 13 medidas mensais do banco com uma leitura independente dos CSVs pelo DuckDB.

```bash
SNAPSHOT=$(.venv/bin/python -m real_data comcat_full acquire | tail -1)
.venv/bin/python -m real_data comcat_full prepare "$SNAPSHOT"
.venv/bin/python -m real_data comcat_full validate
```

`acquire --help` mostra as opções de período. O catálogo remoto muda, e uma nova aquisição pode devolver outro snapshot. Para reconstruir este, use seus arquivos locais.
