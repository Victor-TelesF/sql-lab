# ComCat · Catálogo sísmico global

O USGS reúne parâmetros de redes contribuintes no ANSS ComCat. O laboratório usa o evento preferencial de cada identificador, com instante de origem entre 2020-01-01 inclusive e 2025-01-01 exclusivo, em UTC, tipo sismo e magnitude de pelo menos 4,5 conforme a origem. O recorte local tem **37.274 eventos** em cinco arquivos CSV. A API é pública. Credite o USGS e as redes contribuintes conforme indicado na procedência. [Documentação do catálogo](https://www.usgs.gov/programs/earthquake-hazards/anss-comprehensive-earthquake-catalog-comcat-documentation) · [API FDSN](https://earthquake.usgs.gov/fdsnws/event/1/) · [Política do USGS](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)

## Estrutura

O schema `comcat` está no PostgreSQL do laboratório. `events` tem uma linha por evento preferencial. `dataset` guarda o manifesto da carga publicada, a data de publicação e o identificador do snapshot. Os CSVs e seus checksums estão em `data/comcat/snapshots/`.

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

## Operação

`python3 lab.py sql` abre o banco preparado. A validação local compara os registros tipados com os CSVs.

```bash
python3 -m real_data comcat validate
```

A manutenção pode adquirir e publicar um novo recorte com `acquire` e `prepare ID_DO_SNAPSHOT`. `acquire --help` mostra as opções de intervalo UTC, magnitude mínima e limites geográficos. O catálogo remoto é mutável. Para reconstruir a fotografia instalada, use seu snapshot local.
