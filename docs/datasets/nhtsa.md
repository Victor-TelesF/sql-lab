# Campanhas de recall da NHTSA

O schema `nhtsa` reúne **15.435 campanhas de recall** recebidas nos Estados Unidos de 01/01/2010 a 20/11/2026, com os textos sobre o defeito, a consequência e o conserto, e os **248.698 registros de produtos** dessas campanhas. A carga lê o arquivo `FLAT_RCL_POST_2010.zip` da NHTSA, na edição de 29/11/2026. São 13.785 campanhas de veículos, 1.378 de equipamentos, 203 de pneus e 69 de cadeirinhas infantis. [Arquivos da NHTSA](https://www.nhtsa.gov/nhtsa-datasets-and-apis#recalls) · [Desafios](../../challenges/real/README.md#segurança-veicular--recalls-da-nhtsa)

## Dicionário

### `nhtsa.campaigns`

Uma linha por campanha.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `campaign_id` | text | não | PK | Identificador da campanha na NHTSA, com o ano, uma letra para o tipo de produto e um número. Dez campanhas de dezembro de 2021 têm uma letra dentro do número. |
| `received_on` | date | não |  | Data em que a NHTSA recebeu o relatório de defeito. |
| `recall_type` | text | não |  | Tipo de produto: `Vehicle` (veículo), `Equipment` (equipamento), `Tire` (pneu) ou `Child Seat` (cadeirinha). |
| `manufacturer` | text | não |  | Empresa que apresentou o relatório, com o nome da época. A mesma empresa pode ter mais de um nome. |
| `potential_units` | integer | não |  | Unidades potencialmente afetadas pela campanha inteira. A mesma unidade pode estar em mais de uma campanha. |
| `component` | text | não |  | Categoria principal do componente, em inglês. Quando a campanha tem mais de uma, é a primeira em ordem alfabética, como o portal do DOT mostra. |
| `defect_summary` | text | não |  | Texto que descreve o defeito, em inglês. Até meados de 2012 costuma vir todo em maiúsculas. |
| `consequence_summary` | text | não |  | Texto com o risco que o defeito traz. |
| `corrective_action` | text | não |  | Texto com o conserto oferecido e os contatos. |
| `notes` | text | sim |  | Observações do recall. Alguns textos têm marcação HTML. |
| `do_not_drive` | boolean | não |  | Verdadeiro quando há aviso para não dirigir o veículo até o conserto. |
| `park_outside` | boolean | não |  | Verdadeiro quando há aviso para estacionar ao ar livre, pelo risco de incêndio. |
| `initiated_by` | text | sim |  | Quem deu início ao recall: `MFR` (o fabricante), `ODI` (setor de investigação de defeitos da NHTSA) ou `OVSC` (setor que fiscaliza as normas de segurança). |
| `manufacturer_campaign_number` | text | sim |  | Número que o fabricante deu à campanha. |
| `owners_notified_on` | date | sim |  | Data em que o fabricante avisou os donos. Há datas impossíveis, como 1111-11-11. |
| `record_created_on` | date | não |  | Data de criação do registro na NHTSA. |
| `regulation_part` | text | sim |  | Parte do regulamento federal relacionada, quase sempre nula. |
| `safety_standard` | text | sim |  | Número da norma federal de segurança veicular (FMVSS) descumprida, em texto. Nulo quando não há norma informada. |

### `nhtsa.products`

Uma linha por registro de produto. Cada campanha tem pelo menos um.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `record_id` | integer | não | PK | Número sequencial do registro no arquivo da NHTSA. |
| `campaign_id` | text | não | FK → `campaigns` | Campanha a que o produto pertence. |
| `make` | text | não |  | Marca do veículo ou equipamento. |
| `model` | text | não |  | Modelo. |
| `model_year` | smallint | sim |  | Ano do modelo. Nulo quando é desconhecido ou não se aplica (`9999` na origem). |
| `component` | text | não |  | Componente completo, com os níveis separados por dois-pontos. |
| `product_manufacturer` | text | não |  | Fabricante do produto, que pode ser diferente de quem apresentou o relatório. |
| `production_began_on` | date | sim |  | Início da fabricação dos produtos afetados. |
| `production_ended_on` | date | sim |  | Fim da fabricação dos produtos afetados. Em 234 registros vem antes do início. |
| `part_name` | text | sim |  | Nome da peça informado pelo fabricante. |
| `part_description` | text | sim |  | Descrição da peça informada pelo fabricante. |
| `part_number` | text | sim |  | Código da peça informado pelo fabricante. |

`nhtsa.dataset` registra o snapshot, o manifesto e o instante de publicação. O campo `RCL_CMPT_ID` do arquivo original, um código interno do componente, ficou de fora.

| Tabela | Linhas | PostgreSQL com índices |
|---|---|---|
| `nhtsa.campaigns` | 15.435 | 17 MB |
| `nhtsa.products` | 248.698 | 51 MB |

## Cuidados

Os dados ficam como a NHTSA os publica. Só os espaços nas bordas foram retirados.

- `potential_units` é o total da campanha. Depois de juntar com `nhtsa.products`, esse total se repete em cada produto e não pode ser somado.
- 1.622 campanhas têm mais de uma categoria de componente. `campaigns.component` traz só a principal; a lista completa está em `products.component`.
- `manufacturer` traz o nome da época. A Navistar, por exemplo, aparece como International Motors em `product_manufacturer`.
- Os textos mudam de estilo: 1.716 descrições de defeito, de 2010 a 2012, vêm todas em maiúsculas, e 1.496 campanhas têm marcação HTML em algum texto.
- Há datas impossíveis. `owners_notified_on` vai de 1111-11-11 a 2027-08-16, e 17 valores são anteriores a 2010. Nas datas de fabricação há anos como 0022 e 3019, e em 234 registros o fim vem antes do início.
- 20.986 registros de produtos repetem outro em todos os campos, exceto `record_id`.
- 2010 é o primeiro ano do arquivo e 2026 está incompleto.

## Recorte dos desafios

NR01 a NR04 e PB04 usam as 1.073 campanhas recebidas em 2024. Até 29/12/2026, a tabela tinha só essas campanhas, sem textos, lidas da exportação do Department of Transportation (DOT). As mesmas campanhas estão na tabela atual, com tipo, unidades e categoria de componente idênticos. Dois campos seguem agora o critério da NHTSA:

- **Data:** em 12 campanhas, o DOT mostra o dia seguinte. A causa da diferença não foi identificada. A `24V728000` muda de mês, de outubro para setembro.
- **Fabricante:** em 41 campanhas, o DOT mostra outro nome para a empresa, em geral o atual. Com os nomes da NHTSA, 2024 tem 262 fabricantes em vez de 257.

A versão anterior está em `data/backups/nhtsa_20261229.dump`, e a exportação do DOT continua no snapshot, em `dot-2024.csv`. [Avaliação](nhtsa-avaliacao.md) · [Aceitação de 29/11/2026](nhtsa-acceptance.md)

## Conferência

`tests/nhtsa_acceptance.py` relê o arquivo com o DuckDB e compara todas as colunas das duas tabelas, linha a linha. Depois compara as campanhas de 2024 com a exportação do DOT.

## Acesso e reprodução

Abra o PostgreSQL de estudo com `python3 lab.py sql`.

```sql
SELECT * FROM nhtsa.campaigns ORDER BY campaign_id LIMIT 5;
```

A importação aceita só os quatro arquivos da edição avaliada, com os hashes fixados no módulo. Use a pasta de aquisição preservada ou os próprios arquivos do snapshot local. Se a tabela antiga ainda existir, o `prepare` a substitui na mesma transação.

```bash
SNAPSHOT=$(.venv/bin/python -m real_data nhtsa acquire --from-directory data/nhtsa-pilot/2026-11-29)
.venv/bin/python -m real_data nhtsa prepare "$SNAPSHOT"
.venv/bin/python -m real_data nhtsa validate
```

Atribuição a *National Highway Traffic Safety Administration, Office of Defects Investigation, U.S. Department of Transportation, Recalls Data*. Os dados são de domínio público do governo dos EUA. [Ficha federal](https://catalog.data.gov/dataset/recalls-data)
