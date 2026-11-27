# SQL Lab

Laboratório privado de PostgreSQL para abrir um desafio, explorar o banco e investigar por conta própria. Dados inteiramente sintéticos; nenhum conhecimento prévio da implementação é necessário.

## Começar

Requisitos: Docker com Compose v2 ou superior e Python 3.10+ (sem bibliotecas adicionais). Execute na raiz do repositório, no terminal do WSL/Linux/macOS; no Windows, use `python` no lugar de `python3`.

```bash
python3 lab.py up
python3 lab.py sql
```

O primeiro comando sobe o PostgreSQL, aplica migrations, popula o conjunto `small` e valida o ambiente. O segundo abre o terminal SQL. Para conectar uma extensão do VS Code: servidor `localhost`, porta `5502`, banco `sql_lab`, usuário `lab`, senha `sql_lab_local_only`. Essas credenciais são exclusivas do laboratório local. Opcionalmente copie `.env.example` para `.env` antes da primeira execução para alterá-las.

Escolha uma pergunta em [desafios](challenges/README.md). O [dicionário](docs/data-dictionary.md) explica o significado dos dados. Não há SQL de solução, técnicas sugeridas ou resultados esperados nos enunciados.

Salve suas tentativas em `workspace/` e, se quiser, suas soluções em `solutions/`: ambas são locais e ignoradas pelo Git. Crie as pastas quando precisar. Para executar um arquivo:

```bash
python3 lab.py run workspace/minha_consulta.sql
```

## Uso cotidiano

```bash
python3 lab.py status
python3 lab.py validate
python3 lab.py down
```

`down` mantém os dados. `up` com a mesma escala e semente mantém os dados existentes; para um conjunto diferente, a ferramenta exige uma substituição explícita. A validação verifica o laboratório, não suas respostas.

| Escala | Clientes | Pedidos | Posições de telemetria antes das falhas |
|---|---:|---:|---:|
| small | 300 | 1.200 | 9.600 |
| medium | 3.000 | 30.000 | 120.000 |
| large | 12.000 | 300.000 | 1.200.000 |

```bash
python3 lab.py seed --scale medium --seed 2026 --replace
python3 lab.py validate
```

`--replace` apaga e repopula apenas as tabelas dos domínios registrados; suas consultas locais permanecem. Índices e tabelas adicionais permanecem, mas referências externas podem impedir a substituição. A transação desfaz a carga inteira se algo falhar. Use `up --scale medium` para retomar esse conjunto sem substituí-lo.

O núcleo contém comércio e telemetria. Novos domínios entram de forma independente; veja [extensão e operação](docs/maintenance.md). O conteúdo antigo permanece no histórico Git.
