# Auditoria e correção do PostgreSQL — schema `serv`

Auditoria executada em **25/10/2026**, com data-base **25/10/2026** e fuso
`America/Fortaleza`. Foram examinadas todas as cinco tabelas reais, com
**36.050 registros**, 30 colunas, 21 constraints e cinco sequências.
**1.050 nomes foram corrigidos no banco**, em uma transação. As 126 verificações
finais passaram, e a reexecução do gerador inseriu zero registros.

## 1. Tabelas, problemas e registros afetados

| Tabela | Registros antes/depois | Evidência e causa | Correção aplicada | Registros alterados |
|---|---:|---|---|---:|
| `serv.clientes` | 1.000 / 1.000 | Todos os nomes continham contador de quatro dígitos e hash da carga. O gerador combinava somente dez bases e oito sufixos genéricos, sem relacionar o nome ao setor. | Nomes comerciais únicos, com vocabulário setorial brasileiro e qualificadores naturais. | 1.000 |
| `serv.servico` | 20 / 20 | Todos os nomes tinham o hash entre colchetes. Preços, categorias e custos eram válidos. | Remoção do hash, preservando os nomes dos planos. | 20 |
| `serv.contratos` | 5.000 / 5.000 | Nenhuma violação identificada nas datas, status, duplicações ou relacionamentos. | Nenhuma alteração necessária. | 0 |
| `serv.pagamentos` | 30.000 / 30.000 | Nenhuma violação identificada em valores, precisão, cobrança única, datas, status ou FKs. | Nenhuma alteração necessária. | 0 |
| `serv.servidores` | 30 / 30 | Todos os hostnames tinham o hash da carga. Região, capacidade e custo eram válidos. | Hostnames mnemônicos com região e nomes de árvores, sem o hash ou contador. | 30 |

Exemplos da correção, mantendo os mesmos IDs:

- `Íris Digital 0001 [542cb7d5bd]` → `Instituto de Ensino Acácia do Norte`, setor Educação.
- `Nexus App Start [542cb7d5bd]` → `Nexus App Start`.
- Servidores passam a usar o formato `nx-<região>-<nome mnemônico>`.

A origem sintética foi comprovada comparando **todos os campos dos 36.050
registros** com a geração v1 e o manifesto original: correspondência integral,
sem registros externos à carga. Não houve exclusão nem recriação de dados.
Uma comparação adicional comprovou que **somente as três colunas de nomes
mudaram**. IDs, FKs, datas, valores, categorias, setores e status foram preservados.

## 2. Modelo e relacionamentos

O DDL em [tabelas.sql](tabelas.sql), o `popular.py` completo e a documentação
foram lidos antes de qualquer alteração. O catálogo real confirmou:

- Cinco PKs `BIGINT GENERATED ALWAYS AS IDENTITY`.
- `contratos.id_cliente → clientes.id` e `contratos.id_servico → servico.id`.
- `pagamentos.id_contrato → contratos.id`.
- `UNIQUE (id_contrato, data_vencimento)` em pagamentos.
- Valores monetários `NUMERIC(10,2)`; capacidades inteiras e atividade booleana.
- Somente `contratos.data_fim` e `pagamentos.data_pagamento` aceitam `NULL`.
- Doze checks para datas, domínios de status, valores, capacidade e UF.
- Nenhuma FK liga servidores a serviços ou contratos; não foi inventada essa relação.
- Nenhum trigger de usuário nem política RLS nas tabelas analisadas.

Nenhuma estrutura, constraint, índice, sequência ou política foi alterada.

## 3. Investigação dos IDs

O valor `2329536075333959681` é calculado manualmente pelo script:

```python
base = (1 << 61) + (int(sha256(dataset.encode()).hexdigest()[:10], 16) << 16)
id = base + indice + 1
```

Para `dataset='nexus-cloud-v1'`, essa fórmula produz exatamente o primeiro ID
observado. O `COPY` inclui a coluna `id` explicitamente e aceita esses valores
mesmo nas colunas `GENERATED ALWAYS AS IDENTITY`. Assim, a identidade continua
existindo, mas sua sequência não foi usada na carga.

As cinco sequências têm início e incremento 1, `last_value=1`,
`is_called=false`, sem ciclo e com limite de `BIGINT`. O próximo ID é 1 e não
colide com registros existentes. Não existe evidência de sequência corrompida.
A faixa alta separa as cargas sintéticas de futuras inserções via identidade
normal. **IDs e sequências foram mantidos.** Eles devem continuar sendo tratados
como inteiros de 64 bits nas ferramentas de análise, sem conversão para `float`.

## 4. Correções do código

- `popular.py`: gerador v2 com nomes naturais por setor, nomes de planos sem
  hash e hostnames mnemônicos. O sorteio dos nomes usa um RNG independente para
  preservar a série histórica financeira. Aritmética de preços/custos passou a
  multiplicar `Decimal`, sem multiplicações monetárias diretas com `float`.
- As validações antes feitas com `assert` poderiam desaparecer sob `python -O`.
  Agora usam exceções explícitas e verificam também campos obrigatórios,
  limites, domínios, moedas finitas, precisão, nomes repetidos e marcadores.
  Não foi encontrado valor monetário incorreto já gravado por arredondamento;
  essa mudança previne riscos de geração futura.
- Inspeção do schema reforçada para todas as tabelas, nulabilidade, limites,
  precisão, checks obrigatórios, FKs e unicidade de cobrança.
- Colisões de nomes fora da faixa da carga interrompem novas inserções: trocar
  `--dataset` não duplica o mesmo catálogo com IDs diferentes.
- Manifestos v1 exigem migração explícita, sem sobrescrita ou repopulação automática.
- `corrigir_dados.py`: migração apenas nominal, com confirmação da origem,
  backup validado, bloqueios, transação, validação pré/pós e diário de retomada.
- `auditar.py` e `auditoria.sql`: auditoria reproduzível, somente de leitura.
- `verificar_backup.py`: restauração e comparação efetivas em banco isolado.
- `relatorios/01.sql`: corrigida a consulta incompleta `SELECT ... servidores L`
  para `SELECT ... servidores LIMIT 20;`.

## 5. Segurança, backup e reversão

Antes das correções foi criado o backup **completo do banco**, incluindo os
schemas externos ao escopo, sem alterá-los:

- Arquivo local: `.nexus-seed/backups/antes-auditoria-20261025.dump`.
- Tamanho: **500.993 bytes**.
- SHA-256: `08936a0b462160b6e5a7794d862514e4208117ce57eeaba81fc36a590d765389`.
- Validação: restauração com `pg_restore --exit-on-error --single-transaction`
  em banco temporário; dados, contagens, FKs, definições e sequências conferidos.
- O PostgreSQL reescreveu casts equivalentes nos arrays de checks de status
  durante a restauração; o verificador normaliza especificamente essa conversão.
- Script e manifesto originais preservados em `.nexus-seed/backups/`.

Foi simulada uma falha de validação depois das atualizações e antes do commit:
o rollback deixou **dados, schema, sequências e manifesto originais idênticos**.
Só então a migração definitiva foi executada e validada dentro da transação.
O diário `.nexus-seed/542cb7d5bd.migration.json` permite retomar uma interrupção
entre o commit e a atualização do manifesto.

Não foram executados `DROP SCHEMA`, `DROP TABLE` ou `TRUNCATE CASCADE`.
Somente os bancos temporários criados para restauração/testes foram removidos.
Para recuperar uma cópia integral, restaure o dump em outro banco vazio;
o backup e as evidências locais foram mantidos e não são enviados ao Git.

## 6. Validação SQL após a correção

| Verificação | Resultado |
|---|---|
| Contagem das cinco tabelas | 36.050 registros, sem variação |
| Hashes, UUIDs e contadores artificiais nos textos verificados | 0 ocorrências |
| Campos obrigatórios ausentes e textos vazios/com espaços externos | 0 |
| Duplicações de PK, cobrança, linha sem PK ou nome normalizado | 0 |
| Violações de todos os checks reais | 0 |
| FKs órfãs nas três relações | 0 |
| Contratos anteriores ao cadastro e cronologia do cenário | 0 |
| Pagamento futuro, anterior ao contrato ou status incompatível | 0 |
| Valor não positivo onde proibido, custo negativo ou precisão inválida | 0 |
| Colisão da próxima identidade | 0 em todas as sequências |
| JOIN pagamento → contrato → cliente/serviço | 30.000 linhas e 30.000 pagamentos distintos |
| Soma dos valores, antes/depois e no JOIN | R$ 8.629.204,58, sem diferença |
| Reexecução do gerador corrigido no banco atual | 0 inserções em todas as tabelas |

**126 verificações, nenhuma violação final.** A evidência antes da correção
continha somente três regras não zeradas: 1.000 nomes de clientes, 20 de serviços
e 30 de servidores. As consultas e parâmetros estão nos JSONs de evidência.

Preços de serviços variam de **R$ 29,00 a R$ 4.776,00**, cobranças de
**R$ 23,47 a R$ 4.014,52**, custos de servidores de **R$ 130,34 a R$ 5.563,81**,
e capacidades de **512 a 16.384 GB**. Não foram encontrados extremos que
justificassem alterar valores plausíveis do catálogo e do cenário.

Distribuições preservadas, sem forçar uniformidade:

| Dimensão | Distribuição |
|---|---|
| Setor dos clientes | Tecnologia 266; Comércio 197; Saúde 111; Educação 106; Serviços 104; Indústria 89; Finanças 67; Logística 60 |
| Cidades | 11, com São Paulo 297; Rio de Janeiro 133; Curitiba 97; Belo Horizonte 92; Fortaleza e Recife 80 cada; demais 221 |
| Contratos | Ativos 3.678; cancelados 872; suspensos 450 |
| Cobranças | Pagas 24.048; atrasadas 4.731; pendentes 1.221 |
| Serviços | Quatro categorias com cinco faixas de plano cada; 18 ativos e 2 inativos |
| Servidores | São Paulo 19; Fortaleza 6; Virgínia 3; Frankfurt 2; 29 ativos e 1 inativo |

Cinco níveis por categoria são uma estrutura de catálogo válida, e regiões
internacionais são compatíveis com um provedor brasileiro de nuvem. A ausência
de servidores em manutenção nesta amostra não viola o modelo. Clientes sem
contratos e serviços sem utilização foram preservados para consultas com
`LEFT JOIN`; não são relacionamentos inválidos.

## 7. Teste em banco vazio

**Sete testes automatizados aprovados** em 11,930 segundos. A suíte cria um
banco temporário a partir do DDL original, sem inserir dados no banco de trabalho.
Foram verificados reprodução por semente, fevereiro bissexto e fim de mês,
nomes naturais, valores inválidos, validação sob `python -O`, detecção SQL de
erro de data entre tabelas, colisões, checks, rollback e sequências intactas.

O fluxo completo no banco vazio passou: `--dry-run` persistiu zero registros;
a carga inseriu 36.050; a reexecução inseriu zero; outro `--dataset` foi rejeitado
por duplicação de entidades, sem alterar o banco. A auditoria da nova carga
retornou zero violações. Os bancos temporários foram removidos.

O notebook foi validado com `nbformat`, executado integralmente e exportado para
HTML local. Suas saídas foram conferidas automaticamente. Não houve inspeção
visual em navegador, indisponível neste ambiente; isso não limita os testes SQL.

## 8. Arquivos e evidências

Alterados: [popular.py](popular.py), [test_popular.py](test_popular.py),
[LEIA-ME.md](LEIA-ME.md) e [relatorios/01.sql](relatorios/01.sql).

Criados: [auditar.py](auditar.py), [auditoria.sql](auditoria.sql),
[corrigir_dados.py](corrigir_dados.py), [verificar_backup.py](verificar_backup.py),
este relatório, [notebook](../notebooks/auditoria_serv.ipynb) e as evidências:
[antes](evidencias/antes.json), [depois](evidencias/depois.json),
[correção](evidencias/correcao.json), [backup](evidencias/backup.json) e
[testes](evidencias/testes.json).

Os manifestos, diário, backup e cópias originais ficam no diretório local
`.nexus-seed/`, já ignorado pelo Git. Nenhuma dependência foi acrescentada.
As alterações que já existiam no restante do workspace foram preservadas.

Nenhum defeito confirmado ficou sem correção. Há limites do próprio modelo:
não existem preço contratado, itens de fatura, histórico de reajustes ou datas
de suspensão para reconciliar regras mais específicas. Diferenças entre
cobrança e preço de catálogo, pagamento de dívida após cancelamento e ausência
de algumas categorias de status não foram declaradas erros sem base no modelo.
A auditoria temporal é um retrato da data-base; pendências podem vencer com o
passar dos dias, sem modificar esse retrato histórico.
