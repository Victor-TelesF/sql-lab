# Argo GDAC · Core Argo no Atlântico Sul

O recorte reúne **7.919 perfis de 301 flutuadores** do Core Argo em 2024 entre 45°S e 15°S e entre 50°W e 10°E, com bordas geográficas inclusivas. O índice e os NetCDF vêm do GDAC operado pelo Ifremer. Cada snapshot local registra as versões dos arquivos pelo conteúdo e o instante da aquisição. O índice oficial é atualizado continuamente. O programa Argo disponibiliza os dados livremente e pede reconhecimento em publicações, com referência ao DOI. [Acesso GDAC](https://argo.ucsd.edu/data/data-from-gdacs/) · [Manual do formato](https://oneargo.github.io/argo-format-user-manual/03-format-profil.html) · [Como creditar o Argo](https://argo.ucsd.edu/data/acknowledging-argo/)

## Catálogo PostgreSQL

O schema `argo` contém `profile_files`, com um NetCDF multiperfil por par de centro (`dac`) e flutuador (`wmo`). A chave é o caminho relativo `netcdf_file`. A relação `profiles` tem uma linha por perfil científico selecionado, com referência obrigatória ao arquivo. Seu identificador combina `netcdf_file` e `profile_index` no snapshot ativo. O índice começa em zero e corresponde à dimensão `N_PROF` do arquivo. Um ciclo pode incluir perfis com amostragens diferentes. A relação `dataset` conserva o manifesto da versão publicada.

```mermaid
erDiagram
    PROFILE_FILES ||--|{ PROFILES : "contém"
```

| Campos | Interpretação |
|---|---|
| `dac`, `wmo` (texto) | Centro e identificador do flutuador em `profile_files`. |
| `cycle` (inteiro), `direction` (texto) | Ciclo e direção ascendente (`A`) ou descendente (`D`) do perfil. |
| `observed_at` (instante com fuso), `latitude` e `longitude` (reais) | Tempo UTC e posição em graus decimais. |
| `data_mode`, `position_qc`, `time_qc` (texto) | Modo de processamento e flags de posição e tempo do provedor. |
| `pressure_levels`, `temperature_levels`, `salinity_levels`, `adjusted_pressure_levels` (inteiros) | Níveis preenchidos para pressão bruta, pares de pressão bruta com temperatura ou salinidade, e pressão ajustada. Contagens de presença incluem os diferentes flags de qualidade. |
| `netcdf_file`, `source_profile` (texto), `source_updated_at` (instante com fuso) | Caminho relativo do NetCDF local, arquivo individual indicado no índice do GDAC e data de atualização indexada. |

## Arquivos científicos

Os NetCDF multiciclo preservam as amostras nativas e podem conter perfis fora do recorte catalogado. Cada observação ocupa uma posição na dimensão `N_LEVELS` do seu perfil. `PRES` está em decibares, `TEMP` em graus Celsius e `PSAL` é salinidade prática, descrita como `psu` nos arquivos. As variantes `_ADJUSTED`, `_ADJUSTED_ERROR` e `_QC` documentam ajustes, incertezas e qualidade. Ausências permanecem representadas pelos indicadores de preenchimento do formato. Preserve a associação entre valores de um mesmo nível e consulte os metadados antes de interpretar os flags.

Use `python3 lab.py sql` para abrir o catálogo. No ambiente Python, `real_data.argo.profile_file(snapshot_id, netcdf_file)` resolve o caminho local que pode ser aberto com `netCDF4.Dataset` ou Xarray. Os arquivos estão em `data/argo/snapshots/`.

A manutenção usa `uv run --offline --no-sync python -m real_data argo validate`. `argo acquire --help` mostra como escolher ano e área. `prepare ID_DO_SNAPSHOT` publica metadados de um snapshot local. Use o identificador ativo para atualizar a estrutura anterior e preservar a publicação.
