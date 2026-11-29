# Preços ao consumidor nos Estados Unidos — CPI-U

O recorte reúne 120 níveis mensais do índice geral de preços para consumidores urbanos, de janeiro de 2015 a dezembro de 2024. A série `CUUR0000SA0` representa a média das cidades dos Estados Unidos para todos os itens, sem ajuste sazonal. Atribuição solicitada pelo produtor: *U.S. Bureau of Labor Statistics, Consumer Price Index for All Urban Consumers*. [Definição da série](https://www.bls.gov/cpi/factsheets/cpi-series-ids.htm) · [Condições de reuso](https://www.bls.gov/bls/linksite.htm)

## Dicionário

| Campo em `bls_cpi.observations` | Tipo | Significado |
|---|---|---|
| `month` | `date`, chave primária | Primeiro dia do mês de referência, com uma observação por mês. |
| `index_value` | `numeric(7,3)`, obrigatório | Nível do índice em pontos, preservado com três casas decimais. A média do período de referência 1982–84 corresponde a 100. |

Uma diferença em pontos de índice e uma variação percentual têm unidades distintas. O índice cobre uma cesta agregada e permite acompanhar sua evolução no tempo. A série sem ajuste conserva os efeitos sazonais. O recorte dá suporte a comparações interanuais a partir de janeiro de 2016. [Tabela histórica do BLS](https://www.bls.gov/cpi/tables/supplemental-files/historical-cpi-u-202412.pdf) · [Desafios CP01 a CP04](../../challenges/real/README.md#preços-ao-consumidor--bls-cpi-u)

## Acesso e reprodução

Na raiz do checkout, abra o PostgreSQL com `python3 lab.py sql`. Para conferir a cobertura da instalação:

```sql
SELECT min(month), max(month), count(*) FROM bls_cpi.observations;
```

A relação `bls_cpi.dataset` guarda o identificador, o manifesto da carga e o instante da publicação. O diretório `data/bls_cpi/snapshots/<id>/` conserva o JSON original da API e o CSV extraído da tabela mensal do suplemento do BLS. Em outro checkout, copie esse diretório para o mesmo caminho e execute `prepare` com o identificador. Para importar os arquivos da edição avaliada e reproduzir a publicação:

```bash
SNAPSHOT=$(.venv/bin/python -m real_data bls_cpi acquire --from-directory data/bls_cpi-pilot/2026-11-29)
.venv/bin/python -m real_data bls_cpi prepare "$SNAPSHOT"
.venv/bin/python -m real_data bls_cpi validate
```

Os três comandos funcionam com os arquivos locais. A importação confere os checksums da edição. Uma nova resposta da API pode trazer metadados de execução diferentes, por isso a reprodução exata usa o JSON preservado. [Arquivos e parâmetros do piloto](bls-cpi-avaliacao.md) · [Aceitação da instalação](bls-cpi-acceptance.md)
