# Recalls da NHTSA — avaliação de aquisição

> Registro histórico do recorte de 2024. Em 29/12/2026, `nhtsa.campaigns` passou a ter todas as campanhas desde 2010, lidas do arquivo da NHTSA. [Dicionário atual](nhtsa.md)

Em 29/11/2026, o portal do Department of Transportation (DOT) e o arquivo de registros da National Highway Traffic Safety Administration (NHTSA) forneceram, sem credenciais, as mesmas **1.073 campanhas** com data de recebimento em 2024 nos Estados Unidos. O recorte reúne 950 campanhas de veículos, 109 de equipamentos, 12 de pneus e duas de cadeirinhas infantis. O portal publica uma linha por campanha. No arquivo da NHTSA, 35.882 registros de produtos pertencem a essas campanhas. [Portal do DOT](https://data.transportation.gov/d/6axg-epim) · [Arquivos e API da NHTSA](https://www.nhtsa.gov/nhtsa-datasets-and-apis#recalls)

## Cobertura e comparação

A consulta ao recurso `6axg-epim.csv` selecionou datas de recebimento desde 01/01/2024, inclusive, até 01/01/2025, exclusive. Foram solicitados o identificador da campanha, a data, o tipo, o fabricante, as unidades potencialmente afetadas, o componente e o identificador do fabricante. A ordenação foi por identificador e componente, com limite de 3.000 linhas. A consulta agregada ao mesmo recurso devolveu 1.073 antes do limite.

A leitura offline comparou os dois conjuntos pelo identificador da campanha. As 1.073 chaves, os tipos e as contagens de unidades potencialmente afetadas coincidiram. Em todas as campanhas, a categoria do componente exibida pelo portal apareceu no arquivo da NHTSA. Nesse arquivo, 146 campanhas abrangem mais de uma categoria de componente.

O portal mostra uma data um dia posterior em 12 campanhas e um nome de fabricante diferente em 41. A causa das diferenças de data ficou em aberto. A carga aprovada usa a data, o nome e a categoria exibidos pelo portal do DOT. A comparação por fabricante usa a grafia da edição consultada. As contagens indicam unidades potencialmente abrangidas por campanha. Uma unidade pode aparecer em campanhas distintas.

## Arquivos e decisão

| Arquivo | Procedência | Bytes | SHA-256 |
|---|---|---:|---|
| `dot-2024.csv` | Exportação filtrada do portal do DOT | 116.605 | `413006ea4a9abcb1c9bd8b81e621f1d27c51b0d58b5e3442519ede4e7da37983` |
| `dot-metadata.json` | Metadados de `6axg-epim` | 51.831 | `672ed3f33dd91fdb1bf29bda22739da352c2401b1c83c04de74660368c8235f0` |
| `FLAT_RCL_POST_2010.zip` | Arquivo original da NHTSA | 15.048.276 | `a615e6ac54c7230d5ba0e56332bb899125108d3cc99ebe09357e706475f02b9a` |
| `RCL.txt` | Leiaute de maio de 2025 da NHTSA | 3.053 | `3438cc7e4131efa401dfe6437dbe035607e092c129155dfb411d459d58802203` |

Os quatro arquivos somam 15.219.765 bytes lógicos e ocupam 15.228.928 bytes em blocos no diretório ignorado `data/nhtsa-pilot/2026-11-29/`. Antes da aquisição, havia 987.586.068.480 bytes disponíveis no checkout e 8.354.783.232 em `/tmp`. A conferência leu o membro descompactado de 314.344.629 bytes diretamente do ZIP. O piloto gerou zero bytes de WAL e de backups.

Os metadados do DOT e o catálogo federal indicam domínio público do governo dos EUA para o conjunto *Recalls Data*. A atribuição adotada é *National Highway Traffic Safety Administration, Office of Defects Investigation, U.S. Department of Transportation, Recalls Data*. A avaliação aprovou a instalação das campanhas em PostgreSQL. [Metadados do DOT](https://data.transportation.gov/api/views/6axg-epim.json) · [Ficha federal e licença](https://catalog.data.gov/dataset/recalls-data) · [Leiaute da NHTSA](https://static.nhtsa.gov/odi/ffdd/rcl/RCL.txt)

Durante a seleção, a série `IPUEN311___L000000000` do BLS devolveu oito observações anuais de 2017 a 2024 pela API. A resposta original de 832 bytes está em `data/bls_productivity-pilot/2026-11-29/probe-311-padded.json`, com SHA-256 `83a740a78b17a60c01b5df4839542439fa21462f17f718bfedd6aa207ead3336`. O arquivo XLSX de produtividade por indústria e as tabelas de códigos do BLS retornaram HTTP 403 no download. A confirmação de outra edição tabular disponível offline ficou pendente. [Consulta do BLS](https://api.bls.gov/publicAPI/v2/timeseries/data/IPUEN311___L000000000?startyear=2017&endyear=2024) · [Referência tabular](https://www.bls.gov/productivity/tables/)
