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

## Executando o laboratório

O script inicial cria a tabela `aluno` quando necessário e executa duas
consultas simples:

```bash
psql -f scripts/01.sql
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
