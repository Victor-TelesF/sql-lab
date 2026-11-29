# ICOADS — temperatura da superfície do Atlântico Sul

O recorte reúne as médias mensais de temperatura da superfície do mar e o número de observações que contribuíram para cada média. São 120 meses, de janeiro de 2005 a dezembro de 2014, em 121 células de 2° × 2°. Os centros vão de 15°S a 35°S e de 49°O a 29°O. A amostragem varia entre células e meses. O retângulo inclui parte do continente.

Este produto deriva do *ICOADS Release 3.0.0, Monthly Summaries*, grade *Enhanced* de 2°. O serviço NCSS do NOAA Physical Sciences Laboratory selecionou a região, o período e as duas estatísticas. O laboratório preserva os arquivos como recebidos. A ficha do NCAR indica licença CC BY 4.0. [Produto NOAA/NCEI](https://www.ncei.noaa.gov/products/international-comprehensive-ocean-atmosphere-data-set) · [Resumos mensais e licença no NCAR](https://gdex.ucar.edu/datasets/d548001/) · [Parâmetros e checksums do piloto](icoads-avaliacao.md)

## Dicionário

Cada arquivo NetCDF contém uma variável chamada `sst`. O nome do arquivo identifica a estatística. Uma posição em um arquivo corresponde ao mesmo mês e centro de célula no outro.

| Arquivo ou eixo | Significado e unidade |
|---|---|
| `sst.mean.nc` | Temperatura média mensal da superfície do mar, em °C. |
| `sst.nobs.nc` | Número de observações usadas naquela média. Os valores presentes são inteiros armazenados em ponto flutuante. |
| `time` | Primeiro dia do mês em dias desde 01/01/1800. |
| `lat` | Latitude do centro em graus norte, de −15 a −35 em ordem decrescente. |
| `lon` | Longitude do centro em graus leste, de 311 a 331. Subtrair 360 dá as longitudes de −49 a −29. |
| `NaN` | Lacuna nas duas grades. A causa de uma lacuna e a identidade das plataformas individuais não constam dos resumos. |
| `sst.*.ascii` e `sst.*.das` | Referências OPeNDAP com eixos, inteiros empacotados e atributos para conferência independente. |

## Leitura offline

**Os NetCDF regionais já contêm os valores físicos.** O serviço preservou os atributos de escala e deslocamento dos inteiros originais. Ativar a conversão automática nesses arquivos aplicaria a escala uma segunda vez. O exemplo lê uma célula conhecida a partir da raiz do checkout, com o ambiente científico local.

```python
from scipy.io import netcdf_file
from real_data.snapshots import current_snapshot

pasta = current_snapshot("icoads").directory
for arquivo in ("sst.mean.nc", "sst.nobs.nc"):
    with netcdf_file(pasta / arquivo, mmap=False, maskandscale=False) as grade:
        valor = grade.variables["sst"][0, 0, 5]  # janeiro de 2005, 15°S, 39°O
        print(arquivo, float(valor))
```

A leitura retorna 27,92 °C e 63 observações nessa célula, com a precisão de ponto flutuante do NetCDF.

## Reproduzir a instalação

Com os seis arquivos do piloto disponíveis, execute na raiz do checkout. Para reproduzir em outro diretório de dados, defina `SQL_LAB_DATA_ROOT` antes dos comandos e passe em `--from-directory` o caminho do piloto ou do snapshot preservado.

```bash
SNAPSHOT=$(.venv/bin/python -m real_data icoads acquire --from-directory data/icoads-pilot/2026-11-29)
.venv/bin/python -m real_data icoads prepare "$SNAPSHOT"
.venv/bin/python -m real_data icoads validate
```

A publicação usa os NetCDF no próprio snapshot. Por padrão, `data/icoads/current` identifica o diretório ativo em `data/icoads/snapshots/`. A aquisição exige os hashes do piloto porque o serviço NCSS pode gravar um novo instante de conversão em uma consulta posterior. [Aceitação e espaço](icoads-acceptance.md) · [Desafios de oceanografia](../../challenges/real/README.md#oceanografia--icoads)
