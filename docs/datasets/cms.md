# CMS Open Payments · General Payments

O recorte contém **2.570 registros do ano de programa 2024** com endereço principal de trabalho do recebedor em Vermont (`VT`), na republicação de **30 de junho de 2026**. A fonte é a categoria *General Payments*, que abrange pagamentos e transferências de valor fora de acordos ou protocolos de pesquisa. Pagamentos de pesquisa, participações societárias e registros excluídos têm distribuições próprias. [Visão geral do CMS](https://www.cms.gov/priorities/key-initiatives/open-payments/data) · [Catálogo de 2024](https://openpaymentsdata.cms.gov/dataset/e6b17c6a-2534-4207-a4a1-6746a14911ff)

Cada linha corresponde a um registro submetido, identificado por `record_id`. Um registro pode reunir vários pagamentos. Nesses casos, `payment_date` indica a data do primeiro pagamento declarado no ano de programa. O valor da linha já representa o total em dólares, que inclui transferências em bens ou serviços. O estado indica o endereço profissional principal cadastrado do recebedor. A publicação mostra a situação de cada registro em relação à publicação anterior. Uma única versão permite descrever essa situação, enquanto a reconstrução de valores anteriores exige outras versões. Os dados descrevem pagamentos declarados e, por si só, não demonstram influência clínica ou infração. [Dicionário oficial JSON](https://openpaymentsdata.cms.gov/api/1/metastore/schemas/data-dictionary/items/71ec19df-f5ef-5b99-b43b-e566e22670b7) · [Metodologia do CMS, apêndice C](https://www.cms.gov/files/document/methodology-data-dictionary-document.pdf)

O metadado oficial classifica o acesso como público e indica a referência federal dos EUA sobre uso de obras governamentais. O crédito da fonte é **Centers for Medicare & Medicaid Services (CMS), Open Payments**. A projeção local usa identificadores públicos de perfil e de hospital. Ela omite nomes de profissionais, NPI e endereços detalhados. [Metadados oficiais](https://openpaymentsdata.cms.gov/api/1/metastore/schemas/dataset/items/e6b17c6a-2534-4207-a4a1-6746a14911ff) · [Condições indicadas pelo CMS](https://www.usa.gov/government-copyright)

## Acesso e reprodução

Abra o Python do projeto na raiz ou use o mesmo código em um notebook do laboratório.

```python
from real_data.cms import connect

with connect() as db:
    db.sql("SELECT * FROM cms_general_payments ORDER BY record_id LIMIT 5").show()
```

A manutenção de uma instalação nova usa a CLI de dados reais. `acquire` acessa a API oficial. `prepare` e `validate` operam com o snapshot local. Se o CMS atualizar o catálogo e o CSV mudar, guarde o snapshot validado para reproduzir esta publicação.

```bash
SNAPSHOT=$(.venv/bin/python -m real_data cms acquire)
.venv/bin/python -m real_data cms prepare "$SNAPSHOT"
.venv/bin/python -m real_data cms validate
```

A estrutura em `data/cms/` conserva o CSV, as respostas JSON de conferência, os metadados oficiais e o manifesto em `snapshots/<id>/`. A view lê `prepared/<id>/general-payments.parquet`, indicado pelo arquivo `current`. [Operação](operations.md) · [Aceitação e checksums](cms-acceptance.md)

## Campos de `cms_general_payments`

| Campo | Tipo DuckDB | Significado |
|---|---|---|
| `record_id` | VARCHAR | Identificador do registro atribuído pelo CMS. Chave única nesta publicação. |
| `program_year` | SMALLINT | Ano de programa. Sempre 2024 no recorte. |
| `recipient_state` | VARCHAR | Estado do endereço profissional principal do recebedor. Sempre VT no recorte. |
| `payment_date` | DATE | Data do pagamento ou do primeiro pagamento quando o registro agrega vários. |
| `publication_date` | DATE | Data programada da publicação. Sempre 30/06/2026 neste snapshot. |
| `change_type` | VARCHAR | Situação frente à publicação anterior. Foram observados `NEW` (novo), `CHANGED` (alterado) e `UNCHANGED` (sem alteração). |
| `dispute_status` | VARCHAR | Indicador de contestação do registro pelo recebedor. Todos os valores observados são `No`. |
| `delay_in_publication` | VARCHAR | Indicador do CMS para solicitação de adiamento da publicação. Todos os valores observados são `No`. |
| `recipient_type` | VARCHAR | Grupo do recebedor. Médico, profissional de saúde não médico ou hospital de ensino, com os rótulos originais. |
| `recipient_profile_id` | VARCHAR | Identificador atribuído ao perfil profissional pelo CMS. Nulo para hospitais de ensino neste recorte. |
| `recipient_primary_type` | VARCHAR | Primeiro tipo de prática declarado para o profissional. Nulo para hospitais de ensino neste recorte. |
| `teaching_hospital_id` | VARCHAR | Identificador CMS do hospital de ensino. Nulo para recebedores profissionais neste recorte. |
| `payer_id` | VARCHAR | Identificador da fabricante ou organização de compras em grupo (GPO) que fez o pagamento. |
| `payer_name` | VARCHAR | Nome declarado da fabricante ou GPO que fez o pagamento. |
| `amount_usd` | DECIMAL(15,2) | Valor total declarado na linha, em dólares dos EUA. |
| `payment_count` | INTEGER | Número de pagamentos individuais representados no valor total da linha. |
| `payment_nature` | VARCHAR | Natureza declarada do pagamento ou da transferência de valor. |
| `payment_form` | VARCHAR | Forma da transferência, como dinheiro ou bens e serviços. |
| `related_product` | VARCHAR | Indicador CMS de associação a um produto, com os rótulos `Yes` e `No`. |

[Desafios de pagamentos na saúde](../../challenges/real/README.md#pagamentos-na-saúde--cms-open-payments)
