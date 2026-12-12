Estou reescrevendo a documentação de regras de negócio do meu laboratório de SQL no Notion. Quero continuar o trabalho com você.

## Contexto

- Projeto: /home/victor/Dev/sql-lab. Leia AGENTS.md e docs/proximas-etapas.md antes de começar.
- Banco: PostgreSQL 17 no Docker Compose. Consulte com `docker compose exec -T postgres psql -U lab -d sql_lab` (use heredoc). Há também dados em Parquet/DuckDB e formatos científicos nativos (veja docs/inventario-schemas.md e os dicionários em docs/datasets/).
- Notion: página raiz "SQL Lab — Regras de negócio e fontes de dados" (id 42ec743a-9dc8-81f2-abdd-f12e4a9acdcf), com 29 subpáginas.
- Modelo aprovado: a página do GHCN-Daily (id 42ec743a-9dc8-81e2-9d59-ec6434e84618). Leia-a inteira antes de escrever qualquer outra. As outras 28 estão num formato antigo, resumido demais, e precisam ser reescritas no mesmo padrão.

## O que cada página deve fazer

Eu não conheço bem esses domínios. A página tem que explicar as regras de negócio das tabelas e o que os dados representam no mundo real. Ela não deve responder perguntas de desafio: nada de contas prontas nem consultas SQL de solução.

Siga as seções do modelo, adaptando ao que a fonte tiver:
1. Em uma frase (o que é a fonte, quais schemas/arquivos).
2. Termos do domínio (glossário dos termos técnicos que aparecem na página).
3. O que os dados representam (o que é uma linha/observação no mundo real, quem mede, unidades).
4. As tabelas e como se relacionam (chave e grão de cada tabela; uma tabela por relação com cada coluna e o que ela guarda; algumas linhas reais de exemplo).
5. Como a ausência de dado é representada (zero vs NULL vs linha ausente, sentinelas como -9999, quando se aplicar).
6. Códigos e flags: o significado oficial de **todas** as letras/códigos que aparecem no banco (conte no banco quais aparecem), com quantidade e um exemplo real de cada. Liste também os previstos pela documentação que não aparecem.
7. Como os arquivos viram tabelas (formato bruto, filtros da carga, validação feita).
8. O que há nas tabelas hoje (contagens, cobertura no tempo e no espaço).
9. O que estes dados não representam (limites).
10. A ciência ou o contexto por trás.
11. Para ler mais.

## Regras de trabalho

- Antes de escrever, leia a documentação oficial da fonte (readme, dicionário de dados, manual). Use um agente web-fetch para páginas da web. Leia também o dicionário do projeto em docs/datasets/ e a aceitação correspondente.
- Toda contagem e todo exemplo vem de consulta ao banco ou aos arquivos locais. Não escreva número de memória.
- Separe "o que o campo registra" de "o que o número prova". Não faça afirmações causais ou científicas que os dados não sustentam.
- Quando a fonte oficial só dá o nome de algo e a explicação é sua, diga isso na página.
- Depois de escrever, confira na página publicada cada afirmação que você não verificou, e corrija.
- Uma página por vez. Me mostre o resultado e espere eu aprovar antes de seguir para a próxima.

## Detalhes técnicos do Notion

- Use notion-update-page com replace_content para reescrever a página inteira (as subpáginas não têm filhas).
- Não use cifrão solto no texto: o Notion interpreta `$...$` como fórmula. Escreva "dólares" ou "USD".
- Se eu disser que a página aparece incompleta ou misturada, é provável que seja cache do aplicativo do Notion. Confira o estado pela API (fetch e get-version-changes) antes de supor erro.

## Ordem sugerida e ids (todos começam com 42ec743a-9dc8-)

Primeiro as fontes reais com mais códigos e regras de interpretação:
- Core Argo: 8181-ae05-dcb863007f44
- EIA-930: 8141-aa4c-f6f045dfc804
- ICOADS: 818a-a33b-f12ebd258a60
- NHTSA: 81b7-b71c-ee64a3d91b74

Depois as demais reais:
- ComCat: 81cc-8f09-edabbadc4f2d
- NYC TLC: 814e-add7-c99c1e66394c
- SDSS: 8120-b121-d5e36a47b421
- Gaia: 813e-8532-f225ff1aa8a9
- SEC EDGAR: 81d8-863e-c500f69bb43d
- RIPE RIS: 81ef-939d-f96e1eca8ac9
- BTS: 81b7-a357-d246427c5e6a
- CMS Open Payments: 8158-8a68-e5c060164837
- FAF: 815a-851f-dc2ea98be879
- OPSD: 81cb-a98d-cde6565ff95b
- BEA: 81ad-acc4-c9dbf756d049
- Exoplanetas: 8101-a3a9-f5a8c0cc9f86
- World Bank: 811d-bd67-f1386837afbf
- MRTS: 8123-9bf8-e456baf7e5e9
- M3: 81af-b8c0-d79ed72474d7
- CPI-U: 81eb-8146-ee6708d91121

Por último as sintéticas (deixe claro que os dados são gerados e quais regras o gerador segue):
- Comércio: 813c-96c3-f8d600b3bf31
- Telemetria: 813b-85b2-e0b37f0aa1fc
- Finanças: 81b0-a713-c1cfd5dfd3ce
- Meteorologia: 8166-8419-e5215fb64ef9
- Oceanografia: 81de-a5ff-e88562b03755
- Logística: 813c-b532-cfe528fd4e90
- Infraestrutura: 81f5-8ef9-ddc04c3aab1e
- Benchmark: 81ec-8f02-ec8473f54249

## Não mexa

Há mudanças sem commit que são minhas (visualização, compose, pyproject etc.). Não faça commit nem altere arquivos do repositório sem eu pedir. Este trabalho é só no Notion.

Comece pela página do Core Argo.
