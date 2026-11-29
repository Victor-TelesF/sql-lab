# Aceitação do CPI-U

Em 29/11/2026, o snapshot `2d78ec86e4f2f6bb036e176a32fc71d3c2af9676b5be80d8fd67124bf0eec23e` foi instalado no PostgreSQL do projeto `sql-lab-study`. O manifesto identifica o JSON da API e o CSV local extraído do suplemento do BLS de dezembro de 2024. [Procedência, parâmetros e checksums](bls-cpi-avaliacao.md) · [Dicionário e comandos de acesso](bls-cpi.md)

## Conferência offline

- No banco de estudo, a leitura das 120 datas e níveis coincidiu exatamente com a extração do suplemento. A preparação usou o JSON da API. A verificação independente leu a tabela anual do suplemento e comparou os decimais preservando as três casas. Ambas as publicações descrevem a mesma série do BLS.
- Em projeto Compose e diretório descartáveis, a importação reproduziu o identificador. Repetir a carga preservou o instante de publicação. Alterar o JSON fez a preparação e a importação falharem. Uma falha de inserção após o início da substituição reverteu dados e metadados. A validação também detectou a alteração de 0,001 ponto em um único mês publicado.
- Os pré-requisitos dos desafios cobrem os extremos dos dez anos, a distância de dezembro ao pico anual, os 108 pares interanuais possíveis e os períodos abaixo de um pico anterior, inclusive um período aberto no fim do recorte. [Desafios de preços](../../challenges/real/README.md#preços-ao-consumidor--bls-cpi-u)

A suíte integrada terminou com sucesso em um projeto Compose descartável e uma cópia local dos snapshots em namespace sem rede externa. Foram verificadas as 20 fontes reais e os oito domínios sintéticos no perfil `small`, semente 2026. Os quatro testes unitários dos geradores passaram. O catálogo contém 150 enunciados sintéticos e 80 reais.

Para repetir a conferência da instalação e o teste de falha descartável em Linux/WSL:

```bash
unshare -Urn .venv/bin/python tests/bls_cpi_acceptance.py
```

## Espaço medido

| Componente | Bytes |
|---|---:|
| Snapshot e diretórios em `data/bls_cpi/`, blocos alocados | 32.768 |
| Tabelas do esquema, incluindo TOAST | 24.576 |
| Índices | 32.768 |
| **Incremento da instalação, além do piloto** | **90.112** |
| Cópia do piloto em `data/bls_cpi-pilot/`, incluindo diretórios | 24.576 |
| Avanço do LSN do banco de estudo entre as inspeções | 284.760 |
| Tamanho de `pg_wal` em ambas as inspeções | 1.073.741.824 |
| Aumento de `temp_bytes` do banco de estudo | 0 |
| Backups gerados pelo lote | 0 |

O banco de estudo passou de 2.395.616.947 a 2.395.674.291 bytes. Os contadores de WAL e de arquivos temporários foram lidos antes da carga e depois da conferência no banco. O contador de temporários do PostgreSQL mede gravações de consulta em disco. Em uma medição durante a regressão, a cópia temporária dos recortes anteriores no checkout ocupava 4.108.754.944 bytes. Essa leitura pontual exclui os volumes descartáveis do Docker e a persistência de estudo.

Após a remoção do projeto descartável, o banco de estudo e os diretórios `data/`, `workspace/`, `investigation/` e `solutions/` somaram 6.516.405.939 bytes, incluindo índices e o piloto.
