# Aceitação do recorte NASA Exoplanet Archive

Em 28/11/2026, a carga local do NASA Exoplanet Archive reuniu **4.061 planetas confirmados**, 3.403 hospedeiros, 11 métodos e 61 instalações ou missões de descoberta. O ano catalogado de descoberta vai de 2015 a 2024. A seleção usa a tabela `pscomppars`, com 12 campos e os anos inicial e final inclusivos. A aquisição pelo TAP funcionou sem conta ou chave. As condições de uso em pesquisa e atribuição foram confirmadas no arquivo. A licença de redistribuição da compilação ficou sem confirmação. [TAP](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html) · [FAQ](https://exoplanetarchive.ipac.caltech.edu/docs/faq.html) · [Orientação de atribuição](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html)

## Procedência

O snapshot `08d1d4407b6c3cc4d78bd2c177666deedd2ef0e0304b96201ec7a442ac8a125b` começou a ser extraído às 13:56:56 de Fortaleza (16:56:56 UTC). O manifesto local guarda as URLs com as consultas ADQL completas. Os checksums foram recalculados com `sha256sum`.

| Arquivo | Conteúdo | Bytes | SHA-256 |
|---|---|---:|---|
| `coverage.csv` | Uma contagem independente do catálogo para cada ano de descoberta, dez linhas | 114 | `a7a5e4309b660afa766215477641bd244e7691bba4bb5eb91dd94ed8a2a4381b` |
| `planets.csv` | Seleção dos 12 campos, uma linha por planeta | 1.934.159 | `94516be6f4e0b8752b8e2832b205ab369ec058f58fbb9df65f79a73866d9e598` |

## Conferência offline

- O teste leu os CSVs sem chamar a transformação do carregador. Comparou todos os 12 campos das 4.061 linhas com o PostgreSQL, incluindo as referências, os decimais e os nulos. A distribuição anual das linhas coincidiu com a consulta agregada do TAP.
- A cobertura atende aos quatro enunciados. Há dados de período e raio nos dois métodos de descoberta comparados, hospedeiros com cobertura parcial e pares do mesmo hospedeiro com descobertas em anos distintos e períodos disponíveis. As verificações de população ficam no teste de aceitação. [Enunciados](../../challenges/real/README.md#astronomia--nasa-exoplanet-archive)
- Um projeto Compose descartável reproduziu o snapshot desde os CSVs e manteve o instante de publicação ao repetir a carga. A preparação rejeitou um CSV com checksum divergente e um candidato íntegro com raio inválido. O manifesto e as linhas anteriores permaneceram disponíveis. A validação detectou a alteração de dados publicados no banco descartável.

`unshare -Urn .venv/bin/python tests/real_data_acceptance.py` passou com as 15 fontes reais e os oito domínios sintéticos. A conferência dos índices encontrou 60 enunciados reais e 150 sintéticos. Os quatro testes unitários passaram.

O retrato é o da data de extração. O filtro por ano de descoberta pode incluir parâmetros revistos depois da descoberta. O catálogo pode combinar referências distintas para um mesmo planeta e usar raios calculados. A frequência por método descreve o catálogo selecionado e está sujeita à cobertura de cada método. [Dicionário e acesso](exoplanets.md) · [Descrição da tabela composta](https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html)

## Espaço medido

Antes da aquisição, `df -B1` indicava 987,97 GB disponíveis no checkout e 8,20 GB em `/tmp`. Antes da publicação, o sistema de arquivos do PostgreSQL tinha 1.008,34 GB disponíveis.

| Componente | Bytes |
|---|---:|
| Arquivos locais, incluindo manifesto e diretórios, medidos com `du -sB1` | 1.957.888 |
| Tabelas, índices e TOAST do recorte no PostgreSQL, medidos com `pg_total_relation_size` | 2.310.144 |
| **Persistência atribuída ao recorte** | **4.268.032** |
| Persistência total do laboratório após a carga, incluindo `data/`, banco, `workspace/` e `solutions/` | 4.641.887.923 |
| Pico lógico dos arquivos observados no diretório temporário do teste descartável, com amostragem em intervalos de cerca de 20 ms | 3.818.697 |
| Arquivos temporários do PostgreSQL em `pg_ls_tmpdir()` na inspeção após a carga | 0 |
| WAL lógico do cluster ativo antes e depois da publicação, em 52 segmentos | 872.415.232 |
| Backups gerados pelo lote | 0 |
