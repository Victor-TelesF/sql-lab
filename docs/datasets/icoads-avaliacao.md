# Atlântico Sul — avaliação de um recorte derivado do ICOADS

O piloto de 29/11/2026 confirmou a viabilidade de instalar os resumos mensais de temperatura da superfície do mar da grade *Enhanced* de 2° do ICOADS Release 3.0.0. O período de janeiro de 2005 a dezembro de 2014 cobre dez anos civis dentro da mesma edição histórica. A contagem de observações acompanha cada média e permite identificar onde a amostragem sustenta comparações sazonais. [Produto NOAA/NCEI](https://www.ncei.noaa.gov/products/international-comprehensive-ocean-atmosphere-data-set) · [Resumos mensais no NCAR](https://doi.org/10.5065/D6V40SFD)

## Acesso e procedência

Os seis arquivos retornaram HTTP 200 sem credenciais no THREDDS do NOAA Physical Sciences Laboratory. Os dois NetCDF regionais são os arquivos de estudo propostos. Para reproduzir as consultas, substituir `<estatística>` por `mean` ou `nobs` nos endereços abaixo. Os índices OPeNDAP começam em zero e incluem as duas extremidades.

```text
https://psl.noaa.gov/thredds/ncss/grid/Datasets/icoads/2degree/enh/sst.<estatística>.nc?var=sst&north=-15&south=-35&west=311&east=331&time_start=2005-01-01T00:00:00Z&time_end=2014-12-01T00:00:00Z&accept=netcdf
https://psl.noaa.gov/thredds/dodsC/Datasets/icoads/2degree/enh/sst.<estatística>.nc.ascii?sst%5B2460:1:2579%5D%5B52:1:62%5D%5B155:1:165%5D
https://psl.noaa.gov/thredds/dodsC/Datasets/icoads/2degree/enh/sst.<estatística>.nc.das
```

| Arquivo do piloto | Bytes | SHA-256 |
|---|---:|---|
| `sst.mean.nc` | 61.532 | `805ac0d72c80a8ec409b3b60e09c23ca19407a563b1933327e711f84fd8b26c0` |
| `sst.nobs.nc` | 61.580 | `d15db9d3f41885f78a5d37caa0edb4b56afb11798c0ab1bf515fc3cfc26183e8` |
| `sst.mean.ascii` | 124.787 | `07cbc194e039647035a47dfa6fffdca719acb0682ca0d770b030f046e65b330b` |
| `sst.nobs.ascii` | 124.787 | `fac3070455c952ff538937b98042d728954c41d7164615ef1ec362db7cb2ce43` |
| `sst.mean.das` | 2.163 | `4f73b164245c1e560ceb3cb23bcfd2a17b72f5e5f47787dddf37eef53f29747d` |
| `sst.nobs.das` | 2.215 | `58c5964b2e01de8bf4767c6ce5a10b9cc9b520673070acd553ed3a2229e68f97` |

O NCSS grava o instante de conversão no atributo global `History`. Uma nova resposta pode ter outro checksum mesmo com séries idênticas. A instalação deve partir dos arquivos locais identificados acima.

O projeto ICOADS permite redistribuir seus produtos e pede que os recortes sejam identificados como derivados, com descrição das modificações e indicação dos acervos originais da NOAA e do NCAR. A ficha dos resumos mensais no NCAR informa CC BY 4.0. A atribuição do recorte deve identificar a edição, a grade, as estatísticas, a região, o período e a distribuição pelo NOAA/PSL. [Orientação do ICOADS para citação e redistribuição](https://icoads.noaa.gov/e-doc/R3.0-citation.pdf) · [Licença dos resumos no NCAR](https://gdex.ucar.edu/datasets/d548001/) · [Descrição científica da edição](https://doi.org/10.1002/joc.4775)

## Cobertura verificada offline

Cada posição representa um mês e uma célula de 2° × 2°. Os 121 centros vão de 15°S a 35°S e de 49°O a 29°O, em um retângulo que inclui parte do continente. A longitude nos arquivos usa 311° a 331° leste. Os 120 meses estão presentes nas duas grades e as coordenadas coincidem nas duas interfaces.

| Medição | Resultado |
|---|---:|
| Posições esperadas | 14.520 |
| Posições com média e contagem | 10.771 |
| Posições com ambas ausentes | 3.749 |
| Células com dados em todos / parte / nenhum dos 120 meses | 18 / 84 / 19 |
| Células com dados por mês | 76 a 98 |
| Temperatura média publicada | 12,00 a 30,00 °C |
| Observações por posição preenchida | 1 a 2.266 |
| Soma das contagens publicadas | 2.058.903 |

Em 773 posições a média representa uma única observação. A cobertura varia entre os meses, e apenas 18 células permitem acompanhar uma série completa em toda a década. Um valor ausente deve continuar ausente. As contagens se referem às medições usadas na estatística de temperatura. Os agregados não identificam embarcações, boias ou trajetórias individuais. [Descrição dos resumos e da amostragem](https://gdex.ucar.edu/datasets/d548001/)

## Leitura dos NetCDF e reprodução

O NCSS entregou as duas variáveis `sst` em ponto flutuante, já em °C e número de observações, com `NaN` nas lacunas. Os arquivos conservam os atributos de empacotamento dos inteiros originais. Em janeiro de 2005, no centro 15°S, 39°O, a leitura direta encontrou **27,92 °C**. Ativar `maskandscale=True` no SciPy aplicou a conversão novamente e produziu **322,93 °C**.

O verificador leu os NetCDF com `maskandscale=False`. Em separado, decodificou os inteiros OPeNDAP usando os atributos DAS e tratando `32766` como ausente antes da conversão. Conferiu os três eixos, todas as 14.520 posições de cada estatística, as máscaras e a integralidade das contagens. As contagens coincidiram exatamente e as temperaturas coincidiram com tolerância absoluta de 0,0001 °C. As duas interfaces distribuem o mesmo produto do PSL. Essa comparação valida a seleção e a decodificação das grades, sem reconstituir as médias a partir dos registros individuais.

Para repetir a partir da raiz do checkout com o ambiente local e os arquivos do piloto:

```bash
cd data/icoads-pilot/2026-11-29
sha256sum -c SHA256SUMS && unshare -Urn ../../../.venv/bin/python check.py
```

## Espaço e decisão do lote

Os dois NetCDF somam 123.112 bytes. Com as respostas OPeNDAP e os atributos DAS, os seis downloads somam 377.064 bytes. O diretório local ignorado pelo Git ocupou 405.504 bytes alocados com verificador e lista de hashes. A cópia temporária da primeira consulta usou 61.532 bytes de conteúdo em `/tmp`. A conferência encontrou 987.580.313.600 bytes disponíveis no volume do checkout e 8.354.467.840 bytes em `/tmp`.

O piloto aprovou o recorte para instalação em NetCDF e encerrou com 18 fontes instaladas e 222 desafios. O lote posterior preservou os seis arquivos de origem e publicou as duas grades para leitura offline. [Dicionário e acesso](icoads.md) · [Aceitação da instalação](icoads-acceptance.md)
