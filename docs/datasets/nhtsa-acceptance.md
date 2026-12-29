# Aceitação dos recalls da NHTSA · 29 de novembro de 2026

> Registro histórico do recorte de 2024. Em 29/12/2026, `nhtsa.campaigns` passou a ter todas as campanhas desde 2010, lidas do arquivo da NHTSA. [Dicionário atual](nhtsa.md)

O PostgreSQL de estudo contém **1.073 campanhas** de recall recebidas em 2024 nos Estados Unidos. A consulta local confirmou 257 nomes publicados de fabricantes e 37 categorias de componente. Os quatro enunciados de segurança veicular usam a data e os nomes da edição do Department of Transportation (DOT). Os totais de unidades têm granularidade de campanha. [Dicionário e acesso](nhtsa.md) · [Desafios NR01–NR04](../../challenges/real/README.md#segurança-veicular--recalls-da-nhtsa)

## Validação offline

A conferência independente leu o arquivo detalhado da NHTSA como referência para o conjunto de identificadores, tipos, totais de unidades potencialmente afetadas e categorias de componente. Os 35.882 registros de produto cobrem todas as 1.073 campanhas. O teste também reproduziu as diferenças entre as publicações para 12 datas e 41 nomes de fabricantes e comparou os seis campos publicados com o CSV do DOT. A categoria que o DOT publica consta em todos os grupos correspondentes do ZIP. Em 146 campanhas, o ZIP registra mais de uma categoria. [Procedência, checksums e termos](nhtsa-avaliacao.md)

Em projeto Compose descartável, o teste refez a aquisição e a carga com o mesmo identificador, preservou o instante da publicação na repetição e rejeitou um arquivo com checksum divergente. A falha de inserção simulada preservou o estado anterior. A validação detectou também uma alteração de conteúdo mantendo a mesma contagem. A conferência dos enunciados verificou meses sem campanhas em alguns tipos, listas de componentes com interseção parcial, sequências de pelo menos três meses e casos de concentração em um ou vários fabricantes.

```bash
unshare -Urn .venv/bin/python tests/nhtsa_acceptance.py --reference data/nhtsa-pilot/2026-11-29
unshare -Urn .venv/bin/python tests/nhtsa_acceptance.py
```

A [suíte integrada offline](operations.md#verificar-as-fontes-instaladas) passou com os 21 recortes reais e os oito domínios sintéticos. Os quatro testes unitários dos geradores passaram. Os catálogos conferidos reúnem 150 desafios sintéticos e 84 com dados reais.

## Instalação e espaço

O snapshot `8aa8bf150c46773ce9507776679b0981e5dcd1cfd40d2addc1cd5a6387e88c22` foi instalado às 12h06 no horário de Fortaleza. O diretório do snapshot e seus pais ocupam 15.241.216 bytes em blocos. As relações PostgreSQL, incluindo índices, usam 229.376 bytes. O total persistido da publicação é de **15.470.592 bytes**.

O diretório do piloto foi medido separadamente. A conferência leu o ZIP por fluxo. A reprodução isolada teve pico temporário amostrado de 15.228.928 bytes em `/tmp`, medido a cada 20 ms e sem contar memória ou arquivos do PostgreSQL. O avanço observado no WAL durante a publicação foi de 518.944 bytes na instância de estudo. O lote gerou zero bytes de backups.
