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

## Níveis medidos · `argo.levels`, 06/12/2026

Os níveis das medições foram avaliados em um banco descartável e depois publicados como `argo.levels` no `sql_lab`, com a mesma carga e nova validação completa (5.628.567 linhas e 84.428.505 células sem divergências). `profiles`, `profile_files` e `dataset` não foram alterados. A tabela guarda uma linha por nível, com `pres`, `temp`, `psal`, as três variantes `_adjusted`, os três `_adjusted_error` e as seis flags `_qc`. Ela é identificada por `netcdf_file`, `profile_index` e `level_index`, com chave estrangeira para `profiles`. Os valores são `real` (32 bits, como nos arquivos), e ausência vira `NULL`, tanto no valor de preenchimento quanto em flag em branco.

| Medida | Resultado |
|---|---|
| Níveis carregados | 5.628.567 em 7.912 dos 7.919 perfis catalogados. Sete perfis não têm nenhum valor |
| Tamanho | 1.083 MB com índices |
| Carga | 94 s |
| Validação | 84.428.505 células comparadas com os NetCDF, lidos de forma independente com xarray, sem divergências |

**Decisão de qualidade.** A biblioteca `netCDF4` mascara por padrão valores fora de `valid_min` e `valid_max`. A primeira carga caiu nessa armadilha e a validação a detectou: um `psal = 0,119` virou `NULL`. A carga final mascara só o valor de preenchimento declarado, e a qualidade fica a cargo das flags. Há 171.530 níveis com salinidade fora de 2 a 41 (3% das linhas), que seriam perdidos com a máscara automática. Nessa tabela, a flag `psal_qc` marca 503.585 níveis como 4 (ruim) e 253.072 como 3 (provavelmente ruim).

**Diferença em relação ao catálogo.** `profiles.pressure_levels` soma 5.627.580 porque o extrator atual usa a máscara automática. Na nova tabela há 5.628.067 pressões presentes, 487 a mais, e 500 níveis sem pressão mas com outro valor. Se a tabela for publicada, é preciso decidir se o catálogo muda a regra ou se a diferença fica documentada.


**Operação.** `real_data/argo.py` carrega e valida `argo.levels` junto com o catálogo, em uma única transação. `argo prepare` recarrega as três tabelas de um novo snapshot, e `argo validate` recompara todas as linhas com os NetCDF. Em 06/12/2026, `prepare` de um snapshot novo em banco descartável levou cerca de 130 s e `validate`, cerca de 120 s, e a validação independente com xarray não achou divergências. Uma instalação publicada antes desta versão precisa receber `levels` no manifesto, o que foi feito no `sql_lab`:

```sql
UPDATE argo.dataset SET manifest = jsonb_set(manifest, '{statistics,levels}', to_jsonb((SELECT count(*) FROM argo.levels)));
```

Os scripts independentes de conferência estão em `workspace/argo/`, fora do Git. A suíte `tests/real_data_acceptance.py` não foi estendida nem executada nesta rodada.
