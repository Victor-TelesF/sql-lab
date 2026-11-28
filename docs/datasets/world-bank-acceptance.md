# Aceitação do recorte WDI do Banco Mundial

Em 28/11/2026, o recorte de população, expectativa de vida e PIB por habitante foi instalado no PostgreSQL de estudo. São **450 observações**, com 150 por série e 75 por país para Argentina, Brasil, Chile, Colômbia, México e Peru. Os 25 anos de 2000 a 2024 estão completos nas três séries, com chaves únicas e sem valores ausentes. A API v2 respondeu sem credenciais e informou 11/11/2026 como data de atualização da fonte. [Avaliação inicial](world-bank-avaliacao.md) · [Dicionário e atribuição](world-bank.md)

## Procedência

O snapshot `d256702cdca8596f35caf05dbb1321016e192f23763f2f2b623592400ffab021` começou a ser extraído às 14h11min16s de Fortaleza, 17h11min16s UTC. O manifesto local inclui URLs, seletores, tamanho, SHA-256 e referências da licença e dos termos. As consultas de observações usaram `source=2`, `date=2000:2024` e `per_page=500`. Cada consulta retornou uma página, sem preenchimento de lacunas. Os metadados preservam as definições e os provedores declarados pelo WDI. [Parâmetros da API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures) · [Termos do Banco Mundial](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets)

| Resposta preservada | Bytes | SHA-256 |
|---|---:|---|
| `data/NY.GDP.PCAP.KD.json` | 33.581 | `904bb9a7aaa91d541edd92b0ddee71bdf5f15fe64a9baaf5947a28de15a75507` |
| `data/SP.DYN.LE00.IN.json` | 32.823 | `8a4730f044a4c893ca63b6b14d51cd738abb93c43635475e59da9ef398006162` |
| `data/SP.POP.TOTL.json` | 29.442 | `1c74ab185151c3e177c983fff494c649172ca4ad6b1d8c496bca167291965b49` |
| `observations.xml` | 129.931 | `b7ee1536bf1d74b3514ba8a65124676f36c8126ff91790f68ef771566ed8621e` |
| `metadata/NY.GDP.PCAP.KD.json` | 1.100 | `46689488cd435920647264ede1bfb2d4b51b09800fb36f3d3b1422a0b11ea49d` |
| `metadata/SP.DYN.LE00.IN.json` | 969 | `a39cb6fddfbbb953053690366243dffe77a266c4deae79c46ce5a06da9f5fc31` |
| `metadata/SP.POP.TOTL.json` | 1.099 | `2f8491efc00bf2c0995112ff8e87aba69e5e9d22d0880b22f7e3a4ec757ba05c` |
| `source.json` | 236 | `7196c4bf58e63a75c4576fef063b0fd96cba99c118f9c112dadc4afbbd2a0476` |
| **Total recebido** | **229.181** | |

Os oito hashes foram recalculados com `sha256sum`. Os quatro corpos de observações coincidiram com os da avaliação inicial. As três fichas consultadas indicaram CC BY 4.0. O snapshot identifica o Banco Mundial e o WDI e mantém os provedores específicos nos metadados de cada série. [População](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.POP.TOTL) · [Expectativa de vida](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.DYN.LE00.IN) · [PIB por habitante](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/NY.GDP.PCAP.KD)

## Conferência offline

- Antes da instalação, `unshare -Urn .venv/bin/python tests/world_bank_acceptance.py --snapshot ID_DO_SNAPSHOT` reproduziu a carga em PostgreSQL descartável. O teste leu a consulta XML conjunta diretamente e conferiu todas as 450 chaves e valores decimais com o banco carregado a partir dos JSONs por série.
- A repetição conservou o identificador e o instante da publicação. Uma alteração no JSON com checksum divergente foi rejeitada. Uma falha induzida na inserção depois da limpeza da tabela reverteu a transação e preservou as 450 observações e o manifesto anteriores. A validação detectou uma mudança de valores feita no banco descartável.
- As verificações de população confirmaram as observações usadas nos quatro enunciados, incluindo os valores dos anos extremos, quedas simultâneas dos dois indicadores e períodos de liderança com interrupções. [Enunciados](../../challenges/real/README.md#economia-e-demografia--world-development-indicators)

Após a instalação, `unshare -Urn .venv/bin/python tests/real_data_acceptance.py` passou com as 16 fontes reais e os oito domínios sintéticos no ambiente de estudo. O catálogo tem 64 enunciados reais e 150 sintéticos. Os quatro testes unitários passaram com `.venv/bin/python -m unittest discover -s tests`.

O resultado descreve os seis países e a versão do WDI recebida. As séries demográficas incluem estimativas e podem incluir interpolações. O PIB por habitante está em dólares constantes de 2015. [Unidades e limites de interpretação](world-bank.md)

## Espaço medido

Antes da aquisição, havia 987.965.374.464 bytes disponíveis no checkout e 8.199.380.992 bytes em `/tmp`. Antes da publicação, o sistema de arquivos do PostgreSQL tinha 1.008.339.533.824 bytes disponíveis.

| Componente | Bytes |
|---|---:|
| Snapshot, manifesto e diretórios locais com `du -sB1` | 278.528 |
| Tabelas, índices e TOAST do WDI com `pg_total_relation_size` | 139.264 |
| **Persistência atribuída ao recorte** | **417.792** |
| Persistência total na inspeção após a carga, incluindo banco, `data/`, `workspace/` e `solutions/` | 4.642.133.683 |
| Pico lógico observado de arquivos temporários da reprodução descartável, com amostragem de cerca de 20 ms | 466.477 |
| Arquivos em `pg_ls_tmpdir()` nas inspeções antes e depois da publicação | 0 |
| WAL lógico do cluster de estudo antes e depois, em 52 segmentos | 872.415.232 |
| Avanço do LSN de inserção na janela da publicação, medido para o cluster | 352.624 |
| Backups gerados pelo lote | 0 |
