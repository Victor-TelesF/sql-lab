# Protocolo de benchmark

O workload v1 mede quatro consultas de referência em oito casos. Cada execução compara a configuração inicial com três índices candidatos na mesma instância PostgreSQL. As consultas, os parâmetros de cada caso e o DDL estão versionados. [Consultas e DDL](../domains/benchmark/workloads/v1/) · [Parâmetros e executor](../domains/benchmark/measure.py)

```bash
python3 lab.py up --domain benchmark --scale medium
mkdir -p workspace/benchmark
python3 -m domains.benchmark.measure > workspace/benchmark/medium-2026.json
```

Use uma base local do laboratório, com a carga validada. O protocolo usa os índices instalados como linha de base. Para repetir a referência a partir dos índices iniciais, use uma instância descartável com a mesma imagem, perfil e semente. A CLI de medição mantém uma sessão e uma transação, bloqueia escritas concorrentes na tabela de eventos por toda a comparação e encerra com `ROLLBACK`. Os índices candidatos existem apenas durante a sessão. Se um índice com o mesmo nome já estiver instalado, o PostgreSQL interrompe o experimento e reverte o DDL da sessão.

| Consulta | Casos | População antes de limitar ou agrupar |
|---|---|---|
| Histórico de até 50 eventos recentes | Contas 1, 4 e 204 | 60%, 0,1% e 0% dos eventos, respectivamente |
| Contagem e bytes por conta | Primeiros dez minutos e primeiros 75% dos minutos | A janela curta cobre 5% em `small`, 0,2% em `medium` e 0,025% em `large` |
| Falhas recentes do primeiro plantão | Primeiros 30 minutos | 30 linhas a partir de uma falha por minuto |
| Contagem e bytes por chamada | Contas 1 e 4 consultadas separadamente | 60% e 0,1% dos eventos, respectivamente |

## Medição e leitura do relatório

1. Registre a máquina, a carga concorrente e os limites de CPU e memória do Docker. Mantenha as condições entre as configurações. O JSON inclui a plataforma do cliente, CPUs lógicas, versão do servidor, manifesto da carga, SHA-256 dos arquivos SQL e parâmetros do PostgreSQL.
2. Para cada caso, o executor obtém o resultado de referência, faz um aquecimento e registra cinco repetições. Depois cria os índices candidatos e repete o processo. `--warmups` e `--repetitions` ajustam essas quantidades. Mantenha os mesmos valores ao comparar execuções.
3. O executor compara todas as linhas e valores das duas fases, preservando multiplicidade e a ordem definida para cada caso. Uma diferença invalida o relatório. A saída registra igualdade e número de linhas sem publicar os valores retornados.
4. Compare a mediana e as cinco observações de cada caso. Os planos em JSON usam `EXPLAIN (ANALYZE, BUFFERS, SETTINGS, TIMING OFF)`. O `Execution Time` mede a execução no servidor com instrumentação, incluindo buffers. Planejamento e tempo de execução aparecem em campos próprios. O tempo de transferência do resultado para o cliente fica fora dessa medida. [Opções de EXPLAIN no PostgreSQL 17](https://www.postgresql.org/docs/17/sql-explain.html)
5. Examine os planos, as estimativas de cardinalidade e os acessos a buffers. As fases registram as estatísticas da mesma tabela, as definições e os tamanhos dos índices e o total de bytes adicionais. O protocolo usa as estatísticas da carga e mantém a amostra entre fases. [Estatísticas do planejador](https://www.postgresql.org/docs/17/view-pg-stats.html)

A fase inicial vem primeiro. O aquecimento e a criação dos índices afetam os caches do PostgreSQL e do sistema operacional. Para entender variação entre campanhas, repita o protocolo e registre as condições. Compare os resultados na mesma máquina e trate diferenças próximas da dispersão como inconclusivas. Estas consultas de referência têm parâmetros próprios. Nos desafios, use os casos pedidos no enunciado e aplique o mesmo rigor de comparação de C14 e T10. [Comércio C14](../challenges/commerce/03-avancado/c14.md) · [Telemetria T10](../challenges/telemetry/03-avancado/t10.md)
