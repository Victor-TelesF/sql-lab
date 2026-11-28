# Freight Analysis Framework · Detroit em 2022

O estudo usa a base regional **FAF6.0** do Bureau of Transportation Statistics (BTS), ano-base 2022. Seleciona os fluxos cuja origem ou destino do trecho nos EUA é a região **Detroit–Warren–Ann Arbor, Michigan** (zona FAF `261`, área CFS `26-220`). Um fluxo interno à região atende aos dois critérios e aparece uma vez. A região segue a geografia da Commodity Flow Survey. [Ficha do BTS](https://www.bts.gov/faf) · [Guia oficial, tabelas 1 a 5](https://faf.ornl.gov/faf6/data/FAF6%20User%20Guide.pdf)

## Dicionário

A view DuckDB `faf_flows` preserva os 11 campos do CSV regional. Cada linha reúne estimativas de peso e valor para uma combinação das nove dimensões abaixo. Os valores vazios do CSV ficam como `NULL`. Os códigos de região e mercadoria são texto para preservar zeros à esquerda.

| Campos | Tipo | Significado |
|---|---|---|
| `dms_orig`, `dms_dest` | `VARCHAR` | Zonas FAF onde começa e termina o trecho nos EUA. Em importações, a primeira é a zona de entrada. Em exportações, a segunda é a zona de saída. |
| `fr_orig`, `fr_dest` | `VARCHAR` | Região estrangeira de origem na importação ou de destino na exportação. As oito regiões estão na tabela 4 do guia. |
| `dms_mode` | `UTINYINT` | Modo de transporte no trecho nos EUA. |
| `fr_inmode`, `fr_outmode` | `UTINYINT` | Modo de chegada à zona de entrada dos EUA ou de partida da zona de saída dos EUA. |
| `sctg2` | `VARCHAR` | Mercadoria na classificação SCTG de dois dígitos, detalhada na tabela 2 do guia. |
| `trade_type` | `UTINYINT` | `1` doméstico, `2` importação e `3` exportação. |
| `tons_2022` | `DECIMAL(18,6)` | Peso estimado em milhares de toneladas curtas de 2.000 libras, conforme os metadados incluídos no ZIP. |
| `value_2022` | `DECIMAL(18,6)` | Valor estimado em milhões de dólares constantes de 2022. |

Os modos observados são `1` rodoviário por caminhão, `2` ferroviário, `3` aquaviário, `4` aéreo, `5` múltiplos modos e correio, `6` dutoviário e `7` outros ou desconhecidos. O guia também define a categoria `8` para importações específicas sem modo doméstico. Os campos estrangeiros são todos nulos em fluxos domésticos. Nas importações há preenchimento de origem e modo de entrada e nas exportações há preenchimento de destino e modo de saída.

O FAF agrega estimativas anuais. O recorte permite estudar origem, destino, modo e mercadoria na escala regional. A pesquisa de viagens individuais, itinerários, pontos de fronteira específicos e volumes de rodovias exige outras fontes. [Limites de uso do FAF](https://www.bts.gov/faf/faqs)

## Acesso e reprodução

Na raiz do repositório, abra Python ou Jupyter no ambiente do projeto.

```python
from real_data.faf import connect

with connect() as db:
    db.table("faf_flows").limit(5).show()
```

A tabela de códigos está disponível offline no PDF dentro de `data/faf/snapshots/<snapshot>/`. O arquivo `FAF6_Metadata.xlsx` acompanha o CSV no ZIP original. Para reproduzir offline com os arquivos instalados, use o identificador de `data/faf/current`.

```bash
SNAPSHOT=$(cat data/faf/current)
uv run --offline --no-sync python -m real_data faf prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data faf validate
```

Em uma instalação nova, obtenha o identificador com `uv run --no-sync python -m real_data faf acquire`. A aquisição pública usa o ZIP regional arquivado pela National Transportation Library, o guia da ORNL e os SHA-256 da versão verificada. Os metadados oficiais identificam o conjunto como público sob CC0 1.0. O guia declara domínio público e solicita atribuição. Cite o BTS, a versão FAF6.0 e seu DOI. [DOI do produto](https://doi.org/10.21949/fhgm-g335) · [Metadados oficiais](https://rosap.ntl.bts.gov/view/dot/92758/dot_92758_DS1.json) · [Licença CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

[Aceitação e cobertura medida](faf-acceptance.md) · [Desafios de logística de cargas](../../challenges/real/README.md#logística-de-cargas--freight-analysis-framework)
