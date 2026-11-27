# Operação e extensão

## Organização

```text
domains/<dominio>/migrations/   DDL versionado
seeds/                         geradores determinísticos
challenges/<dominio>/<nivel>/  perguntas e regras de negócio
docs/                          significado dos dados e operação
validation/                    verificações independentes do gerador
tests/                         testes da infraestrutura
workspace/                     tentativas locais, ignoradas
solutions/                     soluções opcionais locais, ignoradas
```

## Decisão de arquitetura

Status: adotada em 2026-11-26. Um PostgreSQL 17 com schemas separados atende ao estudo local sem serviços adicionais. O gerador usa somente a biblioteca padrão de Python e carrega via COPY em uma transação. A alternativa de CSVs versionados aumenta o repositório e dificulta escalas; uma aplicação web seria custo adicional sem melhorar a investigação SQL.

A consequência é que o terminal requer Python e Docker, mas não um ambiente Python com dependências. PostgreSQL 17 foi mantido pela compatibilidade com o ambiente existente; a imagem acompanha correções da série. O conjunto lógico é reproduzível por versão do gerador, escala e semente; tempos e planos de execução dependem da versão, máquina, cache e índices.

## Acrescentar um domínio

1. Crie `domains/<nome>/migrations/001_initial.sql` com schema próprio, chaves e regras estruturais. Arquivos são ordenados pelo nome dentro de cada domínio.
2. Crie um módulo em `seeds/` com funções que recebem semente e dimensões, e retornam linhas. Registre suas tabelas na ordem de dependência em `seeds/registry.py`; a ordem de domínios também é a de migrations/carga. Use nomes internos fixos, nunca entrada externa como identificador SQL.
3. Acrescente as dimensões em `seeds/common.py`, o dicionário, as verificações independentes e os desafios.
4. Rode `python3 lab.py migrate`, carregue explicitamente com `seed --replace` e valide em um banco de teste. Uma nova versão do gerador muda o manifesto e exige substituição explícita.

Migrations aplicadas são imutáveis: crie `002_...sql` para evoluir. O executor registra SHA-256, recusa edição de migrations já aplicadas e serializa operações com um bloqueio transacional. Todo o lote de migrations é atômico. Não use comandos incompatíveis com transação, nem comandos do cliente psql nas migrations. Migrations de um domínio precedem o próximo: dependências cruzadas devem respeitar o registro.

Mantenha enunciados sem nomes de funções SQL, esboços de consulta, pistas de implementação ou respostas. Inclua período, população, unidade, denominador, tratamento de empates/ausências e tolerâncias quando forem necessários para uma resposta verificável. Gabaritos futuros devem ser distribuídos separadamente ou mantidos em `solutions/`, nunca importados pelo fluxo normal.

## Dados e isolamento

O Compose usa o projeto `sql-lab-investigative`, volume próprio e porta local 5502. Isso evita reutilizar o volume do antigo projeto `sql-lab` e o serviço Nexus Cloud na porta 5500. Não reutilize volumes de outra versão principal do PostgreSQL. Alterar as credenciais em `.env` não altera um volume já inicializado.

`seed --replace` é deliberadamente explícito. Não há comando de apagar volume na ferramenta. Dados gerados não entram no Git. Antes de substituir dados com estudos próprios, exporte o que quiser preservar. `workspace/`, `solutions/` e `.env` nunca são apagados pelos comandos do laboratório.

Os únicos índices iniciais são os de chaves primárias. Isso deixa espaço para os desafios de desempenho. Depois de experimentar índices, `seed --replace` preserva os índices; para comparar com a base original, use um projeto Compose e volume de teste separados.

## Verificação

```bash
python3 -m unittest discover -s tests -v
python3 lab.py validate
```

Os testes unitários não precisam do Docker. O teste de integração cria um projeto Docker exclusivo e descarta **somente seu volume de teste** ao final:

```bash
python3 tests/integration.py
```

A validação SQL não importa o gerador; verifica coerência de pagamentos/estornos, cobertura e presença dos cenários. Não é um corretor dos desafios. Os testes de integração verificam repetição, mudança de semente, recusa de substituição implícita, rollback e migrations adulteradas. Consulte [evidências](verification.md) para o que foi executado nesta reconstrução.

Referências de implementação: [COPY no PostgreSQL 17](https://www.postgresql.org/docs/17/sql-copy.html), [inicialização e healthchecks no Compose](https://docs.docker.com/compose/how-tos/startup-order/).
