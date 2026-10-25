# Carga sintética e auditoria

Na raiz do projeto, com as variáveis `PGHOST`, `PGPORT`, `PGUSER`,
`PGPASSWORD` e `PGDATABASE` configuradas pelo Dev Container:

```bash
uv sync --locked
uv run python nexus_cloud/popular.py --seed 42
```

Também é possível fornecer a conexão por `DATABASE_URL`. O script não lê o
`.env` diretamente e não imprime credenciais. Ele exige as cinco tabelas de
`nexus_cloud/tabelas.sql` no schema `serv`; não cria nem altera o schema.

A carga possui 1.000 clientes, 20 serviços, 5.000 contratos, 30.000 pagamentos
e 30 servidores. As empresas usam vocabulário relacionado ao seu setor e
nomes distintos. Serviços têm nomes comerciais de planos e servidores usam
hostnames com região e nome mnemônico. Hashes e números sequenciais não são
anexados aos nomes. A sequência de sorteios financeiros foi preservada para
permitir corrigir a carga v1 sem alterar valores, datas ou relacionamentos.
A aritmética monetária usa `Decimal`, com arredondamento em centavos.

Para validar a carga e desfazer todas as inserções:

```bash
uv run python nexus_cloud/popular.py --seed 42 --dry-run
```

A saída informa as inserções persistidas por tabela. Uma reexecução da mesma
carga informa zero. O modo `--dry-run` também informa zero registros persistidos.
As inserções usam `COPY` em uma única transação. Registros encontrados na faixa
da carga são comparados campo a campo; divergências interrompem a operação.
Nomes já existentes fora da carga impedem que outro `--dataset` duplique o
mesmo catálogo. Use outro banco vazio para uma carga independente.

O script inspeciona tipos, limites, obrigatoriedade, identidades, PKs, FKs,
checks, unicidade de cobrança, índices, triggers e políticas no PostgreSQL.
Alterações incompatíveis interrompem a carga. As validações de Python também
funcionam com `python -O`. Nenhuma constraint é removida.

O diretório local `.nexus-seed/`, ignorado pelo Git, guarda a semente, a data-base,
o banco de origem, metadados e assinatura dos dados. Preserve-o para reexecutar
a carga em outros dias. O manifesto é persistido antes do commit para permitir
retomada. A semente e a data-base não podem mudar na mesma carga.

As chaves sintéticas ocupam uma faixa determinística de `BIGINT`, calculada
pelo identificador da carga. O `COPY` informa as chaves explicitamente, sem
consumir ou reiniciar as sequências `IDENTITY`. Esse comportamento é intencional.
As tabelas são bloqueadas para escrita durante a transação, com espera máxima
de 15 segundos para os locks PostgreSQL.

Na primeira execução a data-base segue `CURRENT_DATE` no fuso
`America/Fortaleza`. Para reproduzir a carga em outro banco vazio, use a mesma
semente, o mesmo `--dataset`, `--as-of AAAA-MM-DD` e outro `--state-dir`.
O manifesto de um banco não é reutilizável diretamente em outro banco.

O cenário cobre três anos anteriores à data-base e vencimentos até 31 dias
adiante. Não existem cadastros, inícios ou pagamentos efetuados futuros.
Cancelamentos têm data de fim e cobranças não ultrapassam essa data neste
cenário. Isso descreve a carga fictícia; não acrescenta regras ao schema.
Valores podem diferir do preço de catálogo por negociação, variação de cobrança
e encargo simulado de 2% para pagamentos após o vencimento. O schema não possui
preço contratado, itens de cobrança nem histórico de reajustes para reconciliar
esses componentes. Nenhuma igualdade financeira adicional é presumida.

## Auditoria somente de leitura

```bash
uv run python -m nexus_cloud.auditar --as-of 2026-10-25 \
  --output .nexus-seed/auditoria.json
```

O auditor usa uma transação `REPEATABLE READ READ ONLY`. Salva contagens,
colunas, constraints, consultas com parâmetros, distribuições, extremos,
quantis monetários, datas por mês, duplicações, órfãos e reconciliação de JOINs.
Não chama `nextval()`. Retorna código 1 quando encontra violações.
As regras temporais estão em `nexus_cloud/auditoria.sql` e são executadas pelo
Python com parâmetros; o arquivo não é um script autônomo para `psql -f`.

Use a data-base do manifesto para auditar o retrato histórico. Sem `--as-of`,
a data atual é usada: uma pendência que vencer depois da carga poderá aparecer
como vencida numa auditoria posterior, sem que o retrato original tenha mudado.

## Correção de cargas v1

A carga auditada em 25/10/2026 já foi migrada para a versão 2. O procedimento
abaixo documenta a migração e permite tratar outra cópia original v1.
A operação só aceita dados integralmente idênticos ao manifesto original e
altera exclusivamente os nomes de clientes, serviços e servidores.

Crie um backup completo, sem sobrescrever um arquivo anterior:

```bash
pg_dump --format=custom --file=.nexus-seed/backups/antes-correcao.dump
uv run python -m nexus_cloud.verificar_backup \
  .nexus-seed/backups/antes-correcao.dump \
  --receipt .nexus-seed/backups/verificacao.json
```

O diretório de destino deve existir. Para conexões exclusivamente via
`DATABASE_URL`, configure as variáveis `PG*` equivalentes antes de executar
`pg_dump`. Não coloque senhas em arquivos versionados.

O verificador exige permissão `CREATEDB`: restaura todo o backup com constraints
em um banco temporário, compara dados e sequências do schema `serv` e suas
definições, e remove somente o banco temporário criado nessa chamada.
Uma normalização específica reconhece casts equivalentes de arrays de texto
nos checks reprocessados pelo PostgreSQL. O recibo registra SHA-256 e assinatura
do banco; qualquer mudança posterior invalida a precondição da migração.

Confira o plano e aplique:

```bash
uv run python -m nexus_cloud.corrigir_dados \
  --backup-receipt .nexus-seed/backups/verificacao.json
uv run python -m nexus_cloud.corrigir_dados \
  --backup-receipt .nexus-seed/backups/verificacao.json --apply
```

A migração usa uma única transação, mantém PKs/FKs e compara todas as colunas
não nominais antes de permitir o commit. Falhas de validação provocam rollback.
Um diário `.migration.json` é persistido antes das atualizações; se houver queda
entre commit e gravação do manifesto, reexecute o mesmo comando para retomá-lo.
O backup, o manifesto e o script v1 foram preservados localmente. Para recuperar
uma cópia completa, restaure o dump em outro banco vazio e confira os dados
antes de qualquer substituição do banco de trabalho.

## Testes e evidências

```bash
uv run python -m unittest nexus_cloud.test_popular -v
```

Os testes PostgreSQL exigem `CREATEDB`, criam um banco isolado a partir do DDL
do projeto e removem somente esse banco ao terminar. Testam carga vazia,
`dry-run`, reexecução, duplicação, colisões, constraints, rollback e erros de
datas entre tabelas. O banco de trabalho não recebe as inserções dos testes.

O relatório está em `nexus_cloud/AUDITORIA.md`. As evidências agregadas estão em
`nexus_cloud/evidencias/`. O notebook `notebooks/auditoria_serv.ipynb` executa o
auditor em modo somente de leitura e mostra as consultas e os resultados.
