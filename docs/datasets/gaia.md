# Gaia DR3 · Astrometria na direção das Plêiades

O recorte inclui todas as fontes retornadas pelo catálogo Gaia DR3 do AIP em um cone ICRS de **1° de raio** centrado em **ascensão reta 56,75° e declinação +24,1167°**. A consulta usa somente a posição em época de referência J2016.0 para selecionar fontes. Há uma linha por `source_id` e o cone inclui fontes do primeiro plano e do fundo. A DR3 usa 34 meses de observações de 2014 a 2017. [Publicação da DR3](https://doi.org/10.1051/0004-6361/202243940) · [Catálogo de origem](https://doi.org/10.17876/gaia/dr.3/1)

Os dados são da missão Gaia da ESA, com processamento pelo Gaia Data Processing and Analysis Consortium (DPAC) e financiamento das instituições participantes do Acordo Multilateral Gaia. O AIP oferece o catálogo sob **CC BY-NC 3.0 IGO**. A preparação local seleciona colunas e converte o formato para Parquet. Use a atribuição e o DOI do catálogo ao publicar trabalhos que utilizem o recorte. [Metadados e licença](https://gaia.aip.de/metadata/gaiadr3/gaia_source/) · [Instruções de crédito](https://gaia.aip.de/cms/credit/)

## Catálogo Parquet e DuckDB

`real_data.gaia.connect()` abre a view `gaia_sources`. As respostas VOTable originais da contagem e das duas consultas complementares ficam em `data/gaia/snapshots/<snapshot>/`. O arquivo de estudo fica em `data/gaia/prepared/<snapshot>/sources.parquet`.

| Campos | Interpretação |
|---|---|
| `source_id` | Identificador Gaia DR3, inteiro de 64 bits. Use o valor inteiro completo ao relacionar registros. |
| `ref_epoch` | Época de referência da posição e do movimento, em ano juliano. Neste catálogo vale 2016.0. |
| `ra`, `dec` | Ascensão reta e declinação ICRS, em graus decimais. |
| `ra_error`, `dec_error` | Incertezas padrão de posição, em milissegundos de arco (mas). A incerteza em ascensão reta inclui o fator cosseno da declinação. |
| `parallax`, `parallax_error` | Paralaxe e incerteza padrão, em mas. A medida pode ser negativa. Valores ausentes são nulos. |
| `pmra`, `pmdec`, `pmra_error`, `pmdec_error` | Componentes do movimento próprio e incertezas padrão, em mas por ano. A componente em ascensão reta inclui o fator cosseno da declinação. |
| `astrometric_params_solved` | Código do ajuste. `3` indica posição, `31` indica solução de cinco parâmetros e `95` indica a solução que também estima o pseudotom de cor (*pseudocolour*). As soluções de posição têm paralaxe e movimento próprio ausentes. |
| `ruwe` | Indicador adimensional da qualidade do ajuste astrométrico. Valores maiores indicam pior ajuste. O recorte conserva valores ausentes e valores acima dos cortes usuais. |
| `duplicated_source` | Flag do processamento Gaia para fontes com indício de duplicação durante o processamento. A chave local continua única. |
| `phot_g_mean_mag` | Magnitude média aparente na banda G. Valores menores correspondem a maior brilho aparente. |

O Parquet conserva as casas decimais disponíveis na resposta VOTable, nulos e sinais. Os valores numéricos contínuos ficam em `DOUBLE`. Consulte a descrição da DR3 para interpretar incertezas, sistemáticas e dependências entre parâmetros. [Dicionário de origem](https://gaia.aip.de/metadata/gaiadr3/gaia_source/)

```python
from real_data import gaia

with gaia.connect() as db:
    db.sql("SELECT * FROM gaia_sources ORDER BY source_id LIMIT 10").show()
```

[Desafios Gaia DR3](../../challenges/real/README.md#astronomia--gaia-dr3) · [Operação](operations.md) · [Aceitação](gaia-acceptance.md)
