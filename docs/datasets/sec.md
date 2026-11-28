# SEC EDGAR/XBRL · Fatos financeiros anuais

O recorte acompanha três indicadores da Apple e da General Electric nos exercícios encerrados em 2022, 2023 e 2024. Cada observação conserva o valor atribuído ao exercício por um relatório anual específico. Um relatório de 2025 pode, por exemplo, trazer um comparativo de 2023. O limite de entrega é 31 de dezembro de 2025, inclusive. Os JSON integrais de Company Facts e Submissions ficam disponíveis offline. [Aquisição manual e termos de uso](sec-piloto.md) · [Evidência da carga](sec-acceptance.md)

## Dicionário PostgreSQL

| Relação | O que representa |
|---|---|
| `sec.companies` | Uma empresa por CIK, com o nome publicado em Submissions. |
| `sec.filings` | Um documento por `(cik, accession)) que contribuiu com pelo menos um fato selecionado. |
| `sec.concepts` | Um conceito por `concept`, com a unidade selecionada no recorte. |
| `sec.facts` | Um valor anual por documento, conceito e encerramento fiscal, com chave `(cik, accession, concept, period_end)`. Cada publicação do mesmo exercício tem seu próprio fato. |
| `sec.dataset` | Snapshot ativo, instante de publicação e manifesto com parâmetros, arquivos, URLs canônicas, bytes, checksums e contagens. |

```mermaid
erDiagram
    COMPANIES ||--|{ FILINGS : "entrega"
    FILINGS ||--|{ FACTS : "publica"
    CONCEPTS ||--|{ FACTS : "define medida e unidade"
```

| Campo | Significado |
|---|---|
| `cik`, `entity_name` | Identificador da empresa com dez dígitos e nome cadastrado em Submissions, em `companies`. |
| `concept`, `unit` | Conceito da taxonomia `us-gaap` e unidade publicada, em `concepts`. `Assets` e `NetIncomeLoss` usam `USD`. `EarningsPerShareDiluted` usa `USD/shares`. |
| `period_start`, `period_end` | Datas inclusivas do exercício em `facts`. Ativos são um saldo no encerramento e têm início nulo. Lucro líquido e lucro diluído por ação cobrem o exercício inteiro. O encerramento do fato pode coincidir com o do relatório ou ser anterior a ele. |
| `value` | Valor publicado, em unidades originais. O tipo PostgreSQL `numeric` preserva as casas decimais e o sinal. |
| `accession`, `form` | Identificador SEC da entrega e tipo do documento em `filings`. O filtro admite 10-K e 10-K/A. |
| `filed`, `report_date` | Data de entrega do documento à SEC e encerramento fiscal do relatório que trouxe o fato. O encerramento pode ser posterior ao exercício comparativo. |
| `primary_document` | Nome do documento principal segundo Submissions. O snapshot contém seus metadados. A leitura do relatório integral requer obter o documento no EDGAR. |

A seleção usa os encerramentos dos 10-K originais, incluindo o de 2021 para determinar o início de 2022. Os fatos de duração precisam começar no dia seguinte ao encerramento anterior. Isso preserva o exercício de 53 semanas da Apple em 2023 e exclui os trimestres da GE que também aparecem em relatórios anuais. Cada observação precisa coincidir com a empresa, o identificador, o formulário e a data de entrega no histórico. Uma mudança de valor entre relatórios pode ser investigada pelos documentos originais. Sua causa contábil fica fora do alcance destes três indicadores.

## Acesso e reprodução

Com o PostgreSQL local em execução, abra `python3 lab.py sql` e use `\d sec.facts` para inspecionar os campos ou `TABLE sec.filings;` para listar os relatórios disponíveis.

Para reproduzir a instalação a partir dos quatro arquivos colocados em `data/sec/inbox/`, execute na raiz do projeto com o ambiente local preparado. A opção `--inbox` permite indicar outra pasta que contenha `companyfacts/` e `submissions/`.

```bash
snapshot=$(.venv/bin/python -m real_data sec acquire) &&
  .venv/bin/python -m real_data sec prepare "$snapshot" &&
  .venv/bin/python -m real_data sec validate
```

A aquisição copia os quatro arquivos para um snapshot identificado pelo conteúdo. A preparação e a validação usam apenas essa cópia e o PostgreSQL local. Para atualizar o modelo de uma instalação anterior, rode `prepare` com o identificador já publicado. A conversão preserva o instante de publicação. [Desafios](../../challenges/real/README.md#finanças--sec-edgarxbrl)
