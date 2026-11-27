# Verificação da reconstrução

Executada em 2026-11-26 com Python 3.14.4, Docker 29.9.2, Compose 5.6.1 e a imagem `postgres:17-bookworm` disponível no ambiente.

| Verificação | Resultado |
|---|---|
| Testes unitários dos geradores | 3 testes aprovados |
| Banco novo e repetição de `up` | Mesmo conteúdo em todas as tabelas e mesmo manifesto |
| Troca de semente sem autorização de substituição | Recusada, dados preservados |
| Troca explícita e retorno à semente original | Conteúdo original reproduzido |
| Falha de restrição durante uma substituição | Transação revertida, dados anteriores preservados |
| Checksum de migration divergente | Aplicação recusada |
| Erro no meio de uma migration | Lote revertido, tabela intermediária ausente |
| Inconsistência financeira inserida no banco de teste | Validação independente falhou como esperado |
| Escala medium | Carga e validação aprovadas |
| Escala large | Carga e validação aprovadas: 300.000 pedidos, 750.265 itens e 1.202.373 mensagens brutas |

A escala grande expôs duas consultas lentas na validação. Elas foram ajustadas para conferir os conjuntos completos sem privilegiar a procura da primeira divergência; a validação completa passou em aproximadamente três segundos neste ambiente. Isso não é uma meta portátil de desempenho.

O banco de uso diário foi deixado em `small`, semente `2026`. Os bancos temporários de integração foram removidos. Nenhum gabarito foi carregado ou publicado. As respostas dos 24 desafios não foram resolvidas nem verificadas nesta reconstrução; os testes cobrem a infraestrutura e os dados.

O ponto de partida foi o commit `738e65551289d44fac9e9a5138a4d9ea48413290` de `Victor-TelesF/sql-lab`. A cópia original no WSL tinha alterações não commitadas e permaneceu intacta. A reconstrução foi feita em outra cópia, na branch `rebuild/investigative-postgres`, mantendo o histórico como ancestral.
