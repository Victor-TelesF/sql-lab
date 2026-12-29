# SEC EDGAR/XBRL · Fatos financeiros da Apple e da General Electric

O schema `sec` traz todos os fatos que as duas empresas entregaram à SEC em formato XBRL, de julho de 2009 a novembro de 2026: balanços, resultados, fluxos de caixa e notas, anuais e trimestrais. Cada valor fica ligado ao documento que o publicou, então o mesmo exercício pode aparecer várias vezes. [Aquisição manual e termos de uso](sec-piloto.md) · [Desafios](../../challenges/real/README.md#finanças--sec-edgarxbrl)

## Dicionário PostgreSQL

| Relação | O que representa | Linhas |
|---|---|---:|
| `sec.companies` | Uma empresa por CIK. | 2 |
| `sec.filings` | Um documento por `(cik, accession)` que publicou pelo menos um fato. | 153 |
| `sec.concepts` | Um conceito por `(taxonomy, concept)`, com rótulo e definição oficiais. | 1.203 |
| `sec.facts` | Um valor por documento, conceito, unidade e período. | 66.503 |
| `sec.dataset` | Snapshot ativo, instante de publicação e manifesto com arquivos, URLs, checksums e contagens. | 1 |

O schema ocupa 20 MB. A General Electric tem 40.899 fatos em 79 documentos e a Apple, 25.604 em 74.

```mermaid
erDiagram
    COMPANIES ||--|{ FILINGS : "entrega"
    FILINGS ||--|{ FACTS : "publica"
    CONCEPTS ||--|{ FACTS : "define a medida"
```

| Campo | Significado |
|---|---|
| `cik`, `entity_name` | Identificador da empresa com dez dígitos e nome cadastrado em Submissions, em `companies`. |
| `taxonomy`, `concept` | Vocabulário e nome do conceito. `us-gaap` tem 1.193 conceitos contábeis. `dei` traz ações em circulação e valor de mercado. `invest` e `ffd` têm poucos conceitos, de derivativos e de taxas de oferta. |
| `label`, `description` | Rótulo e definição em inglês, em `concepts`. Nulos em 27 conceitos que a SEC publica sem texto. |
| `accession`, `form` | Identificador da entrega e tipo do documento, em `filings`. |
| `filed` | Data de entrega do documento à SEC. |
| `fiscal_year`, `fiscal_period` | Exercício e período fiscal **do documento**, segundo a SEC. Um 10-K de 2024 traz também valores de 2023 e 2022 com `fiscal_year` 2024. Nulos em quatro documentos. |
| `report_date`, `primary_document` | Encerramento do período do documento e nome do arquivo principal, segundo Submissions. |
| `unit` | Unidade publicada, em `facts`. `USD` cobre 58.337 fatos. Um conceito pode ter mais de uma unidade. |
| `period_start`, `period_end` | Datas inclusivas do período do valor. `period_start` é nulo nos saldos, como os ativos. |
| `value` | Valor publicado, em unidades originais, com as casas decimais e o sinal. |
| `frame` | Período de calendário que a SEC atribui ao fato, como `CY2024` (ano), `CY2024Q3` (trimestre) ou `CY2024Q3I` (saldo). No máximo um fato por empresa, conceito, unidade e período tem esse código. |

**Cuidados**

- O mesmo valor se repete em vários documentos. Somar ou contar `sec.facts` sem escolher um documento conta o mesmo período mais de uma vez.
- Um relatório traz períodos de três, seis, nove e doze meses do mesmo conceito. A duração vem de `period_start` e `period_end`.
- `report_date` é nulo em 75 dos 153 documentos e `primary_document`, em 73. Os arquivos locais de Submissions só descrevem as entregas recentes: a partir de outubro de 2015 para a Apple e de janeiro de 2019 para a GE. A parte histórica fica em outros três JSON da SEC, que não foram baixados.
- Em 55 fatos, quase todos de ações em circulação, `period_end` é posterior a `report_date`, porque a capa do relatório informa uma data mais recente.
- Company Facts traz só os totais da empresa. Valores por segmento, produto ou região ficam nos relatórios originais.
- O exercício da Apple termina em setembro e o de 2023 teve 53 semanas. O da GE segue o ano civil.

## Recorte dos desafios

SE01 a SE04 usam ativos (`Assets`), lucro líquido (`NetIncomeLoss`) e lucro diluído por ação (`EarningsPerShareDiluted`) dos exercícios de 2022 a 2024, em relatórios 10-K e 10-K/A entregues até 31/12/2025, com valores do exercício inteiro. São 39 fatos em sete documentos.

Até 29/12/2026, o schema tinha só esse recorte. Os 39 fatos foram conferidos como idênticos aos da tabela atual. [Aceitação da época](sec-acceptance.md)

## Conferência

`tests/sec_acceptance.py` lê os quatro JSON sem passar pela carga e compara todos os campos dos 66.503 fatos e dos 1.203 conceitos com o banco. O teste em banco descartável cobriu a substituição das tabelas antigas, a repetição da carga, a recusa de fato duplicado ou sem documento compatível e a detecção de valor alterado.

## Acesso e reprodução

Com o PostgreSQL local em execução, abra `python3 lab.py sql` e use `\d sec.facts` para inspecionar os campos ou `TABLE sec.filings;` para listar os relatórios disponíveis.

Para reproduzir a instalação a partir dos quatro arquivos colocados em `data/sec/inbox/`, execute na raiz do projeto com o ambiente local preparado. A opção `--inbox` permite indicar outra pasta que contenha `companyfacts/` e `submissions/`.

```bash
snapshot=$(.venv/bin/python -m real_data sec acquire) &&
  .venv/bin/python -m real_data sec prepare "$snapshot" &&
  .venv/bin/python -m real_data sec validate
```

A aquisição copia os quatro arquivos para um snapshot identificado pelo conteúdo. A preparação e a validação usam apenas essa cópia e o PostgreSQL local. O snapshot atual é `2166fec372945777ceddea3b4892e89e834b4cc7b8bef019e8db6e40d8e1147a`. Em uma instalação com o recorte antigo, os mesmos comandos substituem as tabelas. [Desafios](../../challenges/real/README.md#finanças--sec-edgarxbrl)
