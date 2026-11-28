# Fechamento da seleção inicial da Fase 2

Em 28 de novembro de 2026, a conferência offline confirmou **14 recortes instalados e 206 desafios**. Cada uma das 13 prioridades do relatório tem um recorte local. O arquivo NIPA do BEA cobre a prioridade de revisões macroeconômicas e o Open Power System Data (OPSD) complementa a seleção. A persistência medida foi de **4,64 GB**, cerca de 7,7% da referência de 60 GB. [Catálogo](README.md) · [Seleção original](research.txt#L160)

## Inventário verificado

Os 14 snapshots ativos referenciam 450 arquivos de origem. A conferência recalculou seus SHA-256 e verificou os tamanhos registrados nos manifestos. Os identificadores abreviados abaixo localizam as versões conferidas. Os dicionários e os registros de aceitação detalham os parâmetros, a procedência e os limites de cada recorte.

| Prioridade | Fonte | Snapshot | Contagem conferida | Arquivos locais (bytes) | PostgreSQL, incluindo índices (bytes) |
|---|---|---|---|---:|---:|
| 1 | [GHCN-Daily](ghcn-acceptance.md) | `9ea97bd6ba8e` | 177.382 linhas diárias, 91.704 medições preenchidas | 53.026.816 | 17.137.664 |
| 2 | [NYC TLC](first-round.md) | `e92493315373` | 41.169.720 corridas, 265 zonas | 693.096.448 | 0 |
| 3 | [USGS ComCat](first-round.md) | `191117a0922f` | 37.274 eventos | 6.934.528 | 11.354.112 |
| 4 | [EIA-930](eia930-acceptance.md) | `5555fe3e0e18` | 535.824 linhas de balanço, 2.591.280 de intercâmbio | 436.822.016 | 480.862.208 |
| 5 | [Core Argo](first-round.md) | `9733d83cbc69` | 7.919 perfis, 301 flutuadores | 2.508.267.520 | 2.498.560 |
| 6 | [SDSS DR19](sdss-acceptance.md) | `92460a5ddc1b` | 1.000 linhas de catálogo, 32 espectros FITS | 51.027.968 | 0 |
| 7 | [SEC EDGAR/XBRL](sec-acceptance.md) | `9285be6aea54` | 39 observações, 7 relatórios anuais | 20.770.816 | 65.536 |
| 8 | [BTS Airline On-Time](bts-acceptance.md) | `771f81e752eb` | 58.622 partidas programadas | 62.717.952 | 0 |
| 9 | [RIPE RIS](ris-acceptance.md) | `c0e61ad105b0` | 232.087 anúncios e retiradas | 3.153.920 | 0 |
| 10 | [CMS Open Payments](cms-acceptance.md) | `fa122fd89466` | 2.570 pagamentos | 2.887.680 | 0 |
| 11 | [FAF6](faf-acceptance.md) | `b5c31c9b72dd` | 62.794 fluxos | 21.692.416 | 0 |
| 12 | [Gaia DR3](gaia-acceptance.md) | `2a999cfc7bca` | 27.536 fontes | 11.382.784 | 0 |
| 13 | [BEA NIPA](bea-acceptance.md) | `82c954b0f80d` | 108 observações em 24 divulgações | 97.611.776 | 122.880 |
| Adicional | [OPSD](opsd-acceptance.md) | `11ad94038847` | 26.280 registros horários | 131.059.712 | 0 |
| | **Total das fontes reais** | | | **4.100.452.352** | **512.040.960** |

As consultas de inventário foram executadas em namespace sem rede externa. No PostgreSQL, uma transação somente leitura conferiu as contagens e os seis manifestos publicados contra os snapshots locais. Para as oito fontes em DuckDB, os comandos `validate` leram os arquivos publicados, e consultas pelas views conferiram as contagens. A verificação dos índices de desafios confirmou os 150 enunciados sintéticos e os 56 reais, quatro por fonte, com arquivos correspondentes. Os quatro testes unitários dos geradores passaram. As evidências de reprodução e rollback são as dos lotes de aceitação vinculados acima. [Comandos de operação](operations.md)

## Ocupação consolidada

Os arquivos locais foram medidos em bytes alocados pelo sistema de arquivos com `du -B1 -d 1 data` e `du -sB1 workspace solutions`. A coluna do inventário inclui todos os arquivos da pasta de cada fonte, inclusive 143.155.200 bytes do snapshot de inspeção da EIA-930 e 10.379.264 bytes da inbox da SEC. O total abaixo inclui os 4.096 bytes do diretório raiz de `data/`.

| Componente persistente | Bytes |
|---|---:|
| `data/`, incluindo origens, arquivos de estudo, manifestos e derivados | 4.100.456.448 |
| Relações dos seis recortes reais no PostgreSQL, incluindo dados e TOAST | 307.511.296 |
| Índices das seis fontes reais, incluindo índices TOAST | 204.529.664 |
| Relações dos oito domínios sintéticos e do schema de controle `lab` | 9.510.912 |
| Índices dos domínios sintéticos e do schema de controle | 4.407.296 |
| Demais componentes do banco, incluindo catálogos | 9.811.635 |
| `workspace/` e `solutions/`, medidos por diretório | 1.384.448 |
| **Total persistente** | **4.637.611.699** |

O subtotal do banco `sql_lab` é de 535.770.803 bytes, medido com `pg_database_size(current_database())`. A decomposição usa `pg_total_relation_size` nas tabelas de cada schema e `pg_indexes_size` nas tabelas e nas relações TOAST correspondentes. O volume contabilizado para o banco de estudo é o do projeto Compose `sql-lab-study`. O ambiente Python e o volume legado ficam fora da referência de persistência. Havia cerca de 988 GB disponíveis no sistema de arquivos do checkout, 1.008 GB no do volume ativo e 8,20 GB em `/tmp`, consultados com `df -B1`.

| Espaço operacional | Medida deste lote |
|---|---|
| Temporários do inventário | Pico de 76.414.171 bytes lógicos no diretório descartável, amostrado em intervalos de cerca de 20 ms durante a extração do CSV FAF. A medição cobre os arquivos observados nesse diretório. |
| Temporários do PostgreSQL | 0 arquivos de trabalho em `pg_ls_tmpdir()` e 0 arquivos de relações temporárias na pasta do banco no instante da inspeção. O contador acumulado de `pg_stat_database` indicava 495 arquivos e 10.106.390.488 bytes, que representam escrita acumulada. |
| WAL do cluster ativo | 872.427.520 bytes alocados em `pg_wal`. `pg_ls_waldir()` listou 52 segmentos, com 872.415.232 bytes lógicos. |
| Backups | 0 bytes gerados pelo lote. A inspeção de `data/` e do diretório de dados do contêiner por nomes de backup e dump encontrou zero arquivos. Backups em outros locais ficam fora da medição. |

## Pendências de termos

- **ALFRED.** A instalação depende de consentimento escrito do Federal Reserve Bank of St. Louis para incorporar o conteúdo do serviço em uma base, conforme o item (p) das proibições. O piloto permanece registrado e o BEA cobre a prioridade de revisões na seleção inicial. [Piloto local](alfred-piloto.md) · [Termos FRED e ALFRED](https://fred.stlouisfed.org/legal/terms/#prohibitions-for-fred-services-and-fred-content)
- **OPSD.** O recorte está aceito para estudo local. A redistribuição segue pendente de confirmação para as séries selecionadas. A ENTSO-E publica categorias de livre reuso sob CC BY 4.0, e os metadados da versão do OPSD usada na carga vieram sem declaração de licença. [Aceitação do recorte](opsd-acceptance.md) · [Termos e lista de reuso da ENTSO-E](https://transparencyplatform.zendesk.com/hc/en-us/articles/40921911218961-Legal-Terms-and-Conditions)
