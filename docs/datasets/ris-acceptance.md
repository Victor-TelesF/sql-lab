# Aceitação do RIPE RIS — 28 de novembro de 2026

O recorte instalado contém **232.087 eventos por prefixo**, com 193.328 anúncios e 38.759 retiradas. O RRC15 recebeu atualizações de 57 pares identificados por endereço e ASN, correspondentes a 29 sistemas autônomos. A amostra abrange 16.761 prefixos. A primeira observação ocorreu às 00h05min00s e a última às 00h09min59s UTC de 1º de janeiro de 2024. Há eventos em cada um dos cinco minutos. [Fonte e condições de uso](ris.md) · [MRT oficial](https://data.ris.ripe.net/rrc15/2024.01/updates.20240101.0005.gz)

## Aquisição e espaço

O servidor respondeu HTTP 200 sem credenciais, com `Content-Length` de 2.253.761 bytes. O recorte usa o produto `updates` do coletor `rrc15`. O tamanho anunciado permitiu limitar a aquisição a 2,26 MB. Para reproduzir este recorte com as mesmas versões, estime 4 MB de arquivos persistentes e 20 MB adicionais para os arquivos de preparação, com base nas medidas abaixo. O sistema de arquivos apresentava 921 GiB disponíveis antes do download.

| Componente instalado | Bytes | SHA-256 |
|---|---:|---|
| MRT original compactado | 2.253.761 | `3ab92e5df12d23480036a0d6080307d8ad0c9f81b2d047d65756af5409a97868` |
| Parquet local | 867.325 | `6844f467982013cc5fe6dde2e79822e04cb9b1164c738070c24e2d42b05c3ad1` |
| Manifesto e ponteiro | 736 | Identidade do snapshot abaixo |
| **Total persistente em arquivos** | **3.121.822** | |

O manifesto registra a URL, os limites UTC, o instante da aquisição e o `Last-Modified` de 1º de janeiro de 2024 às 00h10min06s GMT. Snapshot aceito: `c0e61ad105b0957ae363662be570a608e1fd7961e808c78e1e839a7c5882d799`.

Na reprodução da preparação, o CSV intermediário ocupou 18.241.936 bytes. Enquanto coexistia com o Parquet candidato, a soma desses dois arquivos era 19.109.261 bytes. A saída textual completa do leitor independente ocupou outros 38.219.862 bytes em diretório descartável. São medidas de arquivos, com memória de processo e eventuais temporários da ordenação fora da medição. O recorte usa DuckDB em memória, sem banco persistente adicional, índices, WAL PostgreSQL ou backup do lote.

## Validação independente

O leitor da instalação, `pybgpkit-parser` 0.24.0, expandiu os anúncios e retiradas por prefixo. Uma segunda leitura usou o `bgpdump` 1.6.2 do RIPE NCC. Os seis campos de todos os eventos coincidiram, inclusive as repetições, depois de ordenar as linhas para desconsiderar diferenças de ordem dentro de uma mensagem. O `bgpdump` também identificou 231 mudanças de estado de sessão. Elas permanecem no MRT original. A leitura dos cabeçalhos encontrou 78.543 registros MRT no arquivo. A expansão por prefixo explica por que a contagem da tabela difere da contagem de registros. [Código do bgpdump](https://github.com/RIPE-NCC/bgpdump)

A referência abaixo pode ser reproduzida no Bash a partir da raiz do projeto com `bgpdump` instalado. Cada linha serializa os segundos Unix, o tipo, o endereço do par, seu ASN, o prefixo e o caminho. A retirada termina com o último separador e caminho vazio. O SHA-256 esperado é `ced7c7a5975537afc61385f00f4ff45a0a1aecdf799da5aff3b67deb2b4d6dbf`.

```bash
set -o pipefail
snapshot=$(cat data/ris/current)
bgpdump -m "data/ris/snapshots/$snapshot/updates.20240101.0005.gz" |
  awk -F'|' '$3 == "A" || $3 == "W" {print $2 "|" $3 "|" $4 "|" $5 "|" $6 "|" ($3 == "A" ? $7 : "")}' |
  LC_ALL=C sort | sha256sum
```

No DuckDB 2.0.1, a validação conferiu tipos, unidades de tempo, nulos e a assinatura independente de toda a tabela. A presença de anúncios e retiradas em IPv4 e IPv6, de caminhos diferentes entre pares para um mesmo destino e de retiradas com e sem histórico suficiente sustenta os quatro enunciados. As comparações temporais respeitam a resolução de um segundo. [Desafios de redes](../../challenges/real/README.md#redes--ripe-ris)

Em diretório descartável, a preparação reproduziu o SHA-256 do Parquet. Uma segunda execução manteve o instante de publicação. A tentativa de instalar um MRT truncado com manifesto próprio preservou a versão anterior. A validação também rejeitou um Parquet com o mesmo número de eventos e caminhos alterados. [Testes de aceitação](../../tests/real_data_acceptance.py)

A suíte integrada passou em namespace de rede isolado (`unshare -Urn .venv/bin/python tests/real_data_acceptance.py`). A execução validou as oito fontes reais instaladas e a integridade dos oito domínios sintéticos no banco de estudo. Os quatro testes unitários dos geradores passaram. Os índices conferiram 150 desafios sintéticos e 32 reais. [Comandos de operação](operations.md#verificar-as-fontes-instaladas)
