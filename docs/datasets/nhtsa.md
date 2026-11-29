# Campanhas de recall da NHTSA

O recorte reúne 1.073 campanhas de recall com data de recebimento em 2024 nos Estados Unidos. A carga usa a exportação do Department of Transportation (DOT) de 29/11/2026, com 950 campanhas de veículos, 109 de equipamentos, 12 de pneus e duas de cadeirinhas infantis. [Portal do DOT](https://data.transportation.gov/d/6axg-epim) · [Avaliação e licença](nhtsa-avaliacao.md)

## Dicionário

`nhtsa.campaigns` tem uma linha por campanha. A exportação contém 257 nomes publicados de fabricantes e 37 categorias de componente.

| Campo | Tipo | Significado |
|---|---|---|
| `campaign_id` | `text` | Identificador da campanha atribuído pela NHTSA, chave primária. |
| `received_on` | `date` | Data de recebimento do relatório conforme o DOT. |
| `recall_type` | `text` | Tipo de produto na publicação, entre `Vehicle`, `Equipment`, `Tire` e `Child Seat`. |
| `manufacturer` | `text` | Nome publicado pelo DOT. Variações de grafia permanecem como publicadas. |
| `potential_units` | `integer` | Total de unidades potencialmente afetadas pela campanha. Uma mesma unidade pode estar em campanhas diferentes. |
| `component` | `text` | Categoria de componente que o DOT publica para a campanha. Outros componentes podem constar no arquivo detalhado. |

`nhtsa.dataset` registra o snapshot, o manifesto e o instante de publicação. A comparação com o arquivo detalhado confirmou as chaves e os totais. O DOT apresentou uma data um dia posterior para 12 campanhas e nomes de fabricantes diferentes para 41. Para comparações temporais e por fabricante, use a edição e a fonte indicadas. [Evidência da comparação](nhtsa-avaliacao.md)

## Acesso e reprodução

Abra o PostgreSQL de estudo com `python3 lab.py sql`. Confira a publicação com uma consulta de inspeção.

```sql
SELECT * FROM nhtsa.campaigns ORDER BY campaign_id LIMIT 5;
```

A importação aceita os quatro arquivos da edição avaliada, com os hashes fixados no módulo. Use a pasta de aquisição preservada ou os próprios arquivos do snapshot local.

```bash
SNAPSHOT=$(uv run --offline --no-sync python -m real_data nhtsa acquire --from-directory data/nhtsa-pilot/2026-11-29)
uv run --offline --no-sync python -m real_data nhtsa prepare "$SNAPSHOT"
uv run --offline --no-sync python -m real_data nhtsa validate
```

Atribuição a *National Highway Traffic Safety Administration, Office of Defects Investigation, U.S. Department of Transportation, Recalls Data*. [Desafios NR01–NR04](../../challenges/real/README.md#segurança-veicular--recalls-da-nhtsa) · [Aceitação](nhtsa-acceptance.md) · [Ficha federal](https://catalog.data.gov/dataset/recalls-data)
