# Aceitação do recorte M3

> Registro histórico do recorte de 2018 a 2025. Em 29/12/2026, o schema `m3` passou a ter todas as séries desde 1992. [Dicionário atual](m3.md)

Em 29/11/2026, as **4.608 estimativas mensais** do M3 foram instaladas em `m3.observations` no PostgreSQL de estudo. São 96 meses por combinação de categoria, medida e condição de ajuste sazonal. A cobertura é nacional, de janeiro de 2018 a dezembro de 2025. Todos os valores do recorte são positivos, inteiros em milhões de dólares correntes e coincidem com as três planilhas oficiais. [Dicionário e acesso](m3.md)

## Procedência

O snapshot `2d6cf8a057da29285769ad8cdbecc3e3b16a1398d32bacb509844ad311011d3c` foi importado das quatro cópias oficiais preservadas na avaliação. A carga usa exclusivamente o CSV do ZIP de 03/11/2026 e conserva os valores publicados. Os três XLSX históricos fornecem uma conferência independente da extração a partir de outro formato da mesma pesquisa. O manifesto registra URLs, tamanhos, SHA-256 e parâmetros. Os dois PDFs da comparação histórica permanecem no piloto. [Arquivos, tamanhos e checksums](m3-avaliacao.md#acesso-edição-e-reuso)

Atribuição ao *U.S. Census Bureau, Manufacturers’ Shipments, Inventories, and Orders (M3) Survey*, relatório completo de 03/11/2026, seleção nacional de 2018 a 2025. Os valores são nominais e as respostas se limitam às categorias, aos meses e à edição selecionados. [Política de dados abertos](https://www.census.gov/about/policies/open-gov.html) · [Orientação de citação](https://www.census.gov/about/policies/citation.html)

## Validação offline

- Antes da instalação, o teste abaixo carregou o recorte em um PostgreSQL descartável. A leitura dos XLSX recompôs os valores mensais diretamente das planilhas e comparou todas as 4.608 chaves e valores com o banco.
- A reimportação gerou o mesmo identificador. Repetir a carga preservou o instante de publicação. Alterar o ZIP descartável fez falhar a aquisição e a preparação, preservando os dados anteriores. Uma falha de inserção induzida confirmou a reversão da transação. O teste também verificou a detecção de alterações nos valores publicados.
- A mesma comparação com os XLSX passou no banco de estudo. Os registros de publicação das nove fontes PostgreSQL anteriores e dos oito domínios sintéticos conservaram os mesmos hashes na conferência anterior e posterior à instalação.
- A conferência dos enunciados verificou igualdades e diferenças nos pedidos e embarques, os dois sentidos de inversão por ajuste, ocorrências simultâneas da divergência entre estoque e embarques em cada ano e sequências que chegam aos limites do painel. Com quatro novos enunciados, o catálogo passou a 72 desafios reais e 150 sintéticos. [Desafios do M3](../../challenges/real/README.md#indústria-de-transformação--m3)
- A suíte `tests/real_data_acceptance.py` passou em um namespace sem rede externa, com os dez recortes PostgreSQL carregados em um projeto descartável e os oito recortes DuckDB lidos de cópias locais. Os oito domínios sintéticos foram carregados nesse projeto com o perfil `small` e a semente 2026. Os quatro testes unitários também passaram.

```bash
unshare -Urn .venv/bin/python tests/m3_acceptance.py \
  --snapshot 2d6cf8a057da29285769ad8cdbecc3e3b16a1398d32bacb509844ad311011d3c
```

## Espaço medido

Antes da carga havia cerca de 987,58 GB livres no checkout, 1.006,28 GB no volume do PostgreSQL e 8,35 GB em `/tmp`.

| Componente | Bytes |
|---|---:|
| ZIP e três XLSX originais | 4.441.740 |
| Snapshot, manifesto e diretórios locais, com `du -sB1` | 4.464.640 |
| Tabelas do M3 com TOAST, com `pg_table_size` | 262.144 |
| Índices das tabelas do M3, com `pg_indexes_size` | 270.336 |
| **Persistência incremental do recorte** | **4.997.120** |
| Persistência total após a carga, incluindo banco, `data/`, `workspace/` e `solutions/` | 6.510.991.027 |
| Pico lógico observado nos arquivos da reprodução descartável do M3, com amostras a cada 20 ms | 4.443.910 |
| Incremento nos bytes de temporários de consulta do banco de estudo durante a carga e validação | 0 |
| Tamanho lógico da pasta `pg_wal` nas duas inspeções | 1.073.754.112 |
| Avanço do LSN de inserção durante a carga e validação | 1.264.392 |
| Backups gerados pelo lote | 0 |

O PostgreSQL de estudo passou de 2.395.084.467 para 2.395.616.947 bytes. O total persistente inclui a pasta do piloto. O parser leu o CSV dentro do ZIP e a carga usou tabelas temporárias da sessão PostgreSQL. Os contadores acumulados de arquivos temporários de consulta ficaram iguais nas duas inspeções. O WAL e os diretórios descartáveis da aceitação são externos à persistência medida.
