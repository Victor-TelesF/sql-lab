# SQL Lab com PostgreSQL

Ambiente simples para praticar SQL usando PostgreSQL e um Dev Container do
VS Code. Os dados do banco ficam em um volume Docker e não são enviados ao
GitHub.

## Requisitos

- Docker
- Visual Studio Code
- Extensão **Dev Containers** do VS Code

## Configuração inicial

1. Crie o arquivo local de variáveis de ambiente:

   ```bash
   cp .env.example .env
   ```

2. Edite o `.env` e informe o usuário, a senha e o nome do banco:

   ```dotenv
   POSTGRES_USER=seu_usuario
   POSTGRES_PASSWORD=sua_senha
   POSTGRES_DB=seu_banco
   ```

   O arquivo `.env` é ignorado pelo Git e não deve ser enviado ao GitHub.

3. No VS Code, execute **Dev Containers: Rebuild and Reopen in Container**.
   Em um clone novo, no qual o contêiner ainda não existe, também é possível
   usar **Dev Containers: Reopen in Container**.

## Conexão com o banco

Dentro do Dev Container, as variáveis de conexão já são carregadas. Para abrir
o terminal do PostgreSQL, execute:

```bash
psql
```

Na extensão PostgreSQL do VS Code, use estes dados:

- Host dentro do Dev Container: `postgres`
- Host a partir do computador: `localhost`
- Porta: `5432`
- Usuário, senha e banco: os valores definidos no `.env`

## Banco de dados e schemas

O nome em `POSTGRES_DB` no `.env` é o banco de trabalho do projeto: atualmente
`sql-databased`. Dentro do Dev Container, `psql` usa esse banco por causa da
variável `PGDATABASE` definida em `compose.yaml`. Os comandos `psql -f ...`
também usam essa conexão, a menos que você passe outro banco com `-d`.

Banco e schema são níveis diferentes: cada conexão aponta para um banco, e as
tabelas são criadas dentro de um schema desse banco. Os scripts em `scripts/`
criam tabelas sem qualificar o schema, então elas vão para `public`. O arquivo
`operation/tabelas.sql` qualifica as tabelas com `serv.`, então elas iriam para
o schema `serv` do banco conectado.

Para conferir o contexto antes de executar SQL, dentro do `psql` use:

```sql
\conninfo
SELECT current_database() AS banco,
       current_schema() AS schema_padrao,
       current_user AS usuario;
```

Para listar bancos, schemas e tabelas do banco atual:

```text
\l
\dn
\dt *.*
```

Os bancos `postgres`, `template0` e `template1` são padrões do PostgreSQL.
Além deles, o projeto deve ter o banco definido em `POSTGRES_DB`, inicializado
quando o volume do PostgreSQL é criado. Não confunda escolher um schema com
mudar de banco: schemas não movem tabelas para outro banco.

**Atenção:** `operation/tabelas.sql` contém `DROP DATABASE contratos;`. Essa
instrução pode apagar o banco `contratos` se for executada. Ela não é necessária
para criar o schema `serv` e não deve ser executada no fluxo normal. Confira o
banco com `\conninfo` antes de rodar scripts.

## Executando o laboratório

O script inicial cria a tabela `aluno` quando necessário e executa duas
consultas simples:

```bash
psql -f scripts/01.sql
```

## Python, pandas e Jupyter Notebook

O Dev Container inclui Python 3 e `uv`. Ao criar ou reconstruir o container,
`uv sync --locked` prepara o ambiente `.venv/` usando as versões de
[`pyproject.toml`](pyproject.toml) e `uv.lock`. Para sincronizar manualmente
depois de alterar dependências, execute na raiz do repositório:

```bash
uv sync
```

Mantenha o lockfile no Git para que outros clones usem as mesmas versões das
dependências. Para iniciar o Jupyter Notebook:

```bash
uv run jupyter notebook
```

No VS Code, selecione o interpretador `.venv/bin/python` e, nos notebooks,
selecione o kernel correspondente ao ambiente `.venv`. Também é possível
ativar o ambiente no terminal com `source .venv/bin/activate`. O diretório
`.venv/` é local e ignorado pelo Git; em outro clone, a criação do Dev Container
e o comando `uv sync --locked` recriam-no a partir do manifesto e do lockfile.

As configurações do VS Code usam `.venv` como interpretador e a raiz do
workspace como diretório de trabalho dos notebooks. Assim, no notebook em
`notebooks/`, acesse os CSVs por caminhos relativos à raiz, por exemplo:

```python
import pandas as pd

pesquisadores = pd.read_csv("tabelas/pesquisadores.csv")
```

Para o laboratório completo e progressivo, use a seção seguinte.

## Persistência e reinicialização

O volume `postgres_data` preserva os dados quando os contêineres são parados ou
recriados. Alterar usuário, senha ou banco no `.env` não modifica um banco que
já foi inicializado.

O volume Docker `sql-lab-codex-data` é montado em `/home/vscode/.codex` e
preserva o login, o histórico, as sessões e as configurações do Codex. Assim,
`docker compose down` seguido de `docker compose up --build` pode recriar o
contêiner `dev` sem apagar o estado do Codex.

Na primeira reconstrução depois de adicionar esse volume, faça login no Codex
uma vez. Os próximos rebuilds reutilizarão esse login.

Para apagar o volume e começar do zero, execute no terminal do computador:

```bash
docker compose down --volumes
```

Esse comando apaga definitivamente os dados do PostgreSQL **e também** o login
e o histórico persistidos do Codex. Para uma reinicialização normal, não use a
opção `--volumes`.

## Curso de SQL: do básico ao avançado

O material foi dividido em documentos curtos dentro de [`docs/`](docs/README.md),
com uma sequência do nível básico ao avançado e exercícios com gabarito.

Os scripts correspondentes ficam em [`scripts/curso/`](scripts/curso/README.md).
Para preparar todo o banco de estudos de uma vez:

```bash
psql -v ON_ERROR_STOP=1 -f scripts/curso/00_preparar_tudo.sql
```

Esse comando recria somente o schema `estudo_sql`; as outras tabelas não são alteradas.
