# SDSS DR19 · Espectros ópticos BOSS

O recorte reúne as duas observações diárias da placa **015166**, realizadas em Apache Point (APO), MJD **59250** e **59251**. O produto `spZbest` contém o melhor ajuste espectroscópico reportado pelo pipeline `v6_1_3`. Os 32 FITS `specLite` preservam os dois espectros coadicionados de cada um dos 16 alvos selecionados. Cada coadd diário combina exposições da mesma noite. [Acesso DR19](https://www.sdss.org/dr19/data_access/get_data/) · [Pipeline BOSS](https://www.sdss.org/dr19/software/pipelines/boss/) · [Espectros BOSS](https://sdss.org/dr19/bhm/data/spectra/)

O SDSS considera os dados de suas releases públicas em domínio público. A colaboração solicita referência à publicação correspondente em trabalhos que usem esses dados. [Política de uso](https://www.sdss.org/collaboration/image-use-policy/) · [Publicação DR19](https://doi.org/10.3847/1538-4365/ae4697)

## Catálogo Parquet e DuckDB

`real_data.sdss.connect()` abre a view `sdss_catalog`. Há uma linha por alvo, placa e noite no catálogo de origem, incluídos céu e padrões de calibração. O Parquet fica em `data/sdss/prepared/<snapshot>/catalog.parquet`. A chave local é `(field, mjd, catalog_id)`.

| Campos | Interpretação |
|---|---|
| `field`, `mjd`, `catalog_id`, `sdss_id`, `target_index` | Placa, dia juliano modificado do produto, identificador de catálogo, identificador SDSS e índice de alvo no produto daquela noite. O mesmo `catalog_id` ocorre nas duas noites e pôde ser conferido pelo `sdss_id`. |
| `objtype`, `class` | Tipo da atribuição de fibra e classe do melhor ajuste, respectivamente. Nesta placa, o tipo `QSO` identifica as fibras de ciência e inclui ajustes das classes `GALAXY`, `QSO` e `STAR`. Os demais tipos são `SKY` e `SPECTROPHOTO_STD`. |
| `z`, `z_err`, `zwarning` | Redshift estimado, incerteza de redshift e máscara de avisos do ajuste. Redshift e incerteza são adimensionais. O valor zero da máscara indica ausência de avisos da pipeline. O recorte conserva as incertezas negativas da fonte. |
| `sn_median_all` | Relação sinal-ruído mediana do espectro inteiro, adimensional. |
| `fiber_ra`, `fiber_dec` | Ascensão reta e declinação da fibra, em graus decimais, conforme o catálogo. |
| `wavemin`, `wavemax` | Limites de cobertura reportados pelo ajuste, em Å. O recorte preserva os zeros da fonte. A extensão da grade do FITS e a cobertura aproveitável variam conforme o critério de qualidade. |
| `spectrum_file` | Caminho do FITS em relação ao snapshot publicado. É nulo para observações cujo espectro individual ficou fora da amostra local. |

## Espectros FITS

Em `COADD`, cada linha contém uma amostra. `LOGLAM` é o logaritmo de base 10 do comprimento de onda no vácuo em Å. `FLUX` e `SKY` usam a escala de 10⁻¹⁷ erg s⁻¹ cm⁻² Å⁻¹. `MODEL` é o melhor ajuste na escala de `FLUX`. `IVAR` é a variância inversa de `FLUX` e seu zero sinaliza ausência de peso. `AND_MASK` e `OR_MASK` combinam flags de qualidade das exposições. A extensão `SPALL` reúne metadados do alvo, `ZALL` guarda ajustes alternativos e `ZLINE` contém ajustes de linhas espectrais. [Parâmetros do pipeline](https://www.sdss.org/dr19/bhm/data/parameters/) · [Máscaras DR19](https://www.sdss.org/dr19/data_access/bitmasks/)

```python
from astropy.io import fits
from real_data import sdss

with sdss.connect() as db:
    filename = db.execute(
        "SELECT spectrum_file FROM sdss_catalog WHERE spectrum_file IS NOT NULL LIMIT 1"
    ).fetchone()[0]

with fits.open(sdss.spectrum_file(filename)) as spectrum:
    spectrum.info()
```

Os FITS originais e os três índices de SHA-1 ficam em `data/sdss/snapshots/<snapshot>/`. Consulte os [desafios](../../challenges/real/README.md#astronomia--sdss-dr19), os [comandos de operação](operations.md) e a [aceitação do recorte](sdss-acceptance.md).
