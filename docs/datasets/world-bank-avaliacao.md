# Banco Mundial — avaliação do recorte WDI

Avaliação de 28/11/2026 para a ampliação do SQL Lab. O lote posterior instalou o recorte para estudo offline. [Aceitação da carga](world-bank-acceptance.md) · [Dicionário](world-bank.md)

## Recorte e procedência

Painel anual de 2000 a 2024 para Argentina (`ARG`), Brasil (`BRA`), Chile (`CHL`), Colômbia (`COL`), México (`MEX`) e Peru (`PER`). O recorte oferece 25 anos em comum para comparar evolução econômica e demográfica nas seis economias. A chave é país, indicador e ano. [World Development Indicators](https://databank.worldbank.org/source/world-development-indicators)

| Indicador | Unidade e interpretação | Procedência informada no WDI | Licença |
|---|---|---|---|
| `SP.POP.TOTL` | Pessoas, estimativa populacional no meio do ano | Divisões da ONU, órgãos nacionais de estatística e Eurostat | [CC BY 4.0](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.POP.TOTL) |
| `SP.DYN.LE00.IN` | Anos de expectativa de vida ao nascer sob as condições de mortalidade do período | Divisão de População da ONU, órgãos nacionais de estatística e Eurostat | [CC BY 4.0](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.DYN.LE00.IN) |
| `NY.GDP.PCAP.KD` | PIB por habitante em dólares constantes de 2015 | Estatísticas oficiais nacionais, contas nacionais da OCDE e estimativas do Banco Mundial | [CC BY 4.0](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/NY.GDP.PCAP.KD) |

Na aquisição, preservar a atribuição ao Banco Mundial, à base WDI e aos provedores identificados nos metadados. Registrar a seleção de países, séries e anos como adaptação. Os termos preveem exceções para dados de terceiros quando indicadas nos metadados. As três fichas consultadas exibiam CC BY 4.0 sem condição específica adicional para a série. [Termos dos conjuntos de dados](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets) · [Licenças do catálogo](https://datacatalog.worldbank.org/public-licenses#cc-by)

## Acesso e cobertura verificados

A API v2 respondeu com HTTP 200 sem credenciais. As consultas usaram a fonte `2`, `date=2000:2024` e `per_page=500`, sem preenchimento de lacunas. Cada resposta retornou uma página e informou atualização de origem em 11/11/2026. Os corpos foram conferidos em memória. [Acesso à API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) · [Parâmetros da API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures)

| Resposta oficial | Registros | Valores nulos | Bytes | SHA-256 do corpo consultado |
|---|---:|---:|---:|---|
| [População · JSON](https://api.worldbank.org/v2/country/ARG;BRA;CHL;COL;MEX;PER/indicator/SP.POP.TOTL?source=2&date=2000:2024&per_page=500&format=json) | 150 | 0 | 29.442 | `1c74ab185151c3e177c983fff494c649172ca4ad6b1d8c496bca167291965b49` |
| [Expectativa de vida · JSON](https://api.worldbank.org/v2/country/ARG;BRA;CHL;COL;MEX;PER/indicator/SP.DYN.LE00.IN?source=2&date=2000:2024&per_page=500&format=json) | 150 | 0 | 32.823 | `8a4730f044a4c893ca63b6b14d51cd738abb93c43635475e59da9ef398006162` |
| [PIB por habitante · JSON](https://api.worldbank.org/v2/country/ARG;BRA;CHL;COL;MEX;PER/indicator/NY.GDP.PCAP.KD?source=2&date=2000:2024&per_page=500&format=json) | 150 | 0 | 33.581 | `904bb9a7aaa91d541edd92b0ddee71bdf5f15fe64a9baaf5947a28de15a75507` |
| [Três séries · XML de conferência](https://api.worldbank.org/v2/country/ARG;BRA;CHL;COL;MEX;PER/indicator/SP.POP.TOTL;SP.DYN.LE00.IN;NY.GDP.PCAP.KD?source=2&date=2000:2024&per_page=500&format=xml) | 450 | 0 | 129.931 | `b7ee1536bf1d74b3514ba8a65124676f36c8126ff91790f68ef771566ed8621e` |

Cada uma das 450 combinações esperadas apareceu exatamente uma vez. A comparação dos JSONs por série com o XML conjunto confirmou todas as chaves e valores com precisão decimal. As populações variaram de 15.503.635 a 211.998.573 pessoas, a expectativa de vida de 69,584 a 81,359 anos, e o PIB por habitante de cerca de US$ 3.262 a US$ 14.617 a preços de 2015.

Os checksums identificam as respostas desta consulta. Séries históricas podem ser revisadas, então a aquisição deve registrar seus próprios hashes e manter o conteúdo recebido para reprodução. A cobertura observada vale para as seis economias e os anos selecionados. O WDI documenta diferenças metodológicas entre países e o uso de estimativas e interpolações nas séries demográficas. [Metadados de população](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.POP.TOTL) · [Metadados de expectativa de vida](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.DYN.LE00.IN)

## Espaço e próxima ação

As três respostas JSON somaram 95.846 bytes. Com o XML de conferência, o total observado foi de 225.777 bytes. A ordem de grandeza prevista para os arquivos de origem, metadados, manifesto e 450 observações indexadas no PostgreSQL é de 1 MiB. O checkout tinha 987.965.960.192 bytes livres e `/tmp` tinha 8.199.409.664 bytes livres. A estimativa é incremental. A ocupação do banco, os temporários da carga, o WAL e os backups serão medidos na instalação. [Inventário da seleção inicial](phase-two-closeout.md)

A aquisição seguinte registrou os metadados de origem e confirmou a cobertura, os valores e a reprodução offline em PostgreSQL descartável. [Evidência de aceitação](world-bank-acceptance.md) · [Ponto de retomada](../proximas-etapas.md)
