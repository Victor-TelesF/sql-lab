# Aceitação Gaia DR3 · Astrometria na direção das Plêiades

A aquisição de 27 de novembro de 2026 usou o TAP público do Gaia@AIP, sem autenticação. O serviço da ESA retornou a página de manutenção para a DR4. O AIP oferece o catálogo oficial `gaiadr3.gaia_source` sob CC BY-NC 3.0 IGO. [Estado do arquivo ESA](https://gea.esac.esa.int/archive/) · [Catálogo AIP](https://doi.org/10.17876/gaia/dr.3/1) · [Licença e metadados](https://gaia.aip.de/metadata/gaiadr3/gaia_source/)

O piloto do AIP usou um cone de 0,08° com o mesmo centro e retornou 203 fontes com IDs únicos em 70.154 bytes. Conferiu tipos e unidades dos 16 campos, as três soluções astrométricas e 30 fontes sem paralaxe, movimento próprio e RUWE. O AIP e a tabela Gaia DR3 Lite do GAVO retornaram a mesma contagem de **27.536 fontes** em um cone de 1° de raio no centro ICRS (56,75°, +24,1167°). O tamanho médio do VOTable do piloto projetou transferência de cerca de 9,5 MB para o recorte completo. [Acesso TAP do AIP](https://gaia.aip.de/cms/services/scripted-access/) · [Metadados Gaia DR3 Lite](https://dc.zah.uni-heidelberg.de/__system__/dc_tables/show/tableinfo/gaia.dr3lite)

A consulta única ao AIP excedeu o tempo limite em algumas tentativas. A aquisição divide o cone em duas partes complementares pela declinação central, com as fontes da fronteira no norte. A consulta de contagem cobre o cone inteiro. O manifesto guarda as consultas ADQL, o limite TAP, os parâmetros do cone, as URLs, a data, os tamanhos e os hashes do snapshot `2a999cfc7bca3663627b6af0f52726e134ed4fad902bfac4f4d3b5201500713d`. [Consultas e aquisição](../../real_data/gaia.py) · [Dicionário](gaia.md)

| Resposta do AIP | Linhas de catálogo | Bytes | SHA-256 |
|---|---:|---:|---|
| `count.vot` | | 1.389 | `7f9e5412eb659223473c3e63de1df48aab87d4492e24cd61fdef330e7c60df10` |
| `sources-north.vot` | 14.552 | 4.744.239 | `c5953e694ea7f7cbb8f079eb0367e824c2b17742b0730ef8cae6887dfb23d78f` |
| `sources-south.vot` | 12.984 | 4.238.008 | `4d472bb769f9bd1884d5e2dcc18ba6ce52979f6168b753dcc19189522f5c0991` |
| **Total adquirido** | **27.536** | **8.983.636** | |

## Cobertura

- As duas partes somam a contagem TAP e têm 27.536 IDs distintos de 64 bits. As coordenadas abrangem aproximadamente 55,66° a 57,84° de ascensão reta e 23,12° a 25,11° de declinação. A verificação local conferiu o limite esférico do cone para todas as linhas.
- Há 3.828 soluções apenas de posição, 12.503 de cinco parâmetros e 11.205 de seis parâmetros. Paralaxe, movimento próprio e RUWE estão ausentes nas 3.828 soluções de posição. A magnitude G está ausente em 45 fontes. Entre as paralaxes medidas, 3.603 são negativas. O recorte preserva nulos, sinais e 278 ocorrências da flag de duplicação do processamento.
- O cone é um recorte angular do catálogo e inclui fontes do primeiro plano e do fundo. As incertezas são as reportadas pela DR3. A identificação de membros do aglomerado exige evidência astrométrica adicional.

## Espaço

| Componente | Bytes |
|---|---:|
| Snapshot bruto e manifesto | 8.986.796 |
| Catálogo Parquet | 2.359.789 |
| Ponteiro local | 65 |
| **Persistência em `data/gaia/`** | **11.346.650** |
| VOTable temporário do piloto AIP | 70.154 |
| CSV temporário da preparação | 5.229.232 |

A aquisição promoveu os arquivos temporários da mesma partição por renomeação. A preparação usou até 7.589.021 bytes em arquivos temporários ao gravar o CSV e o Parquet. A reprodução usou um diretório descartável com uma cópia do snapshot. A instalação do Gaia gerou zero bytes de WAL e de backups PostgreSQL. A soma de `data/` com `pg_database_size` do banco de estudo ficou em cerca de **4,22 GB**.

## Verificações

A preparação verificou os checksums de entrada, os parâmetros, o estado da resposta TAP, os tipos e unidades, o cone, as chaves e a coerência entre o tipo de ajuste e as medidas. Comparou todas as linhas do Parquet com os dados de origem antes de publicar o ponteiro. O SHA-256 do Parquet é `56eca365ffcb8160733e4a683a94bccf9fae32d5f8bf1b2844016da69b689f13`. A preparação e a validação pela CLI rodaram com a rede isolada em Python 3.13.15 e DuckDB 2.0.1. [Comandos de operação](operations.md)

A leitura independente com Astropy 8.0.3 conferiu a contagem, todos os identificadores e valores de paralaxe, além da cobertura por tipo de solução e flag de duplicação. A reprodução offline em diretório descartável gerou o mesmo SHA-256 do Parquet e repetir a preparação preservou o ponteiro. Uma contagem alterada com checksum recalculado foi rejeitada sem deslocar a versão válida. A alteração direta em um VOTable também foi rejeitada. Os testes confirmaram a cobertura necessária aos quatro enunciados. [Suíte de aceitação](../../tests/real_data_acceptance.py) · [Desafios Gaia DR3](../../challenges/real/README.md#astronomia--gaia-dr3)

A suíte integrada passou com a rede isolada por `unshare -Urn`. Validou o Gaia ao lado de ComCat, NYC TLC, Argo, EIA-930, SDSS DR19 e dos oito domínios sintéticos no ambiente de estudo. Os quatro testes unitários dos geradores também passaram. O laboratório chegou a **174 desafios**, com 150 sintéticos e 24 reais. [Como repetir a aceitação](operations.md#verificar-as-fontes-instaladas)
