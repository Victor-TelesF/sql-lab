# Aceitação das estimativas de PIB real do BEA · 28 de novembro de 2026

O PostgreSQL contém **108 observações**, de **24 divulgações** para **oito trimestres**. Cada trimestre de 2023 e 2024 tem uma estimativa inicial, uma segunda e uma terceira. O recorte também preserva as reestimativas dos trimestres anteriores a cada divulgação. São 18 mudanças na taxa publicada entre versões consecutivas do mesmo trimestre, seis delas após a terceira estimativa do trimestre. Há 20 mudanças no nível entre versões consecutivas com o mesmo ano de referência. [Dicionário e acesso offline](bea.md)

## Acesso e procedência

A aquisição pública por HTTPS guardou 24 XLSX da seção 1 do NIPA e as 24 planilhas dos comunicados correspondentes. O manifesto registra URLs, tamanhos, SHA-256 e cabeçalhos disponíveis. A aquisição pela CLI reproduziu os 48 checksums do piloto. O identificador do snapshot é `82c954b0f80d8e4f31130a215aa549889813df15800a987b9d3cd1be536e4ca2`. A aquisição começou às 13h37 de 28/11/2026, horário de Fortaleza. [Arquivo NIPA](https://apps.bea.gov/histdatacore/histChildLevels.html?HMI=7&oldDiv=National%20Accounts) · [Arquivo dos comunicados](https://www.bea.gov/news/archive?created_1=All&field_related_product_target_id=451&title=)

Em 22 das 24 divulgações, o nome da pasta do arquivo difere da data publicada. Por exemplo, para a terceira estimativa de 2023 T1 o diretório traz `Third_June-20-2023`, e as duas tabelas arquivadas e a planilha do comunicado trazem 29/06/2023. Usa-se a data dos documentos oficiais. A referência do dólar encadeado muda de 2012 para 2017 na publicação de 28/09/2023. [Comunicado de 29/06/2023](https://www.bea.gov/news/2023/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-industry) · [Atualização abrangente de 2023](https://apps.bea.gov/scb/issues/2023/11-november/1123-nea-comprehensive-update.htm)

O BEA informa que o conteúdo é de domínio público salvo indicação específica e pede atribuição ao órgão. Os documentos examinados para o recorte remetem às estimativas oficiais do BEA. A indicação de pesquisa no arquivo acompanha o aviso de que os números foram substituídos por estimativas mais recentes. [Política de reprodução](https://www.bea.gov/help/faq/147) · [Página do PIB](https://www.bea.gov/data/gdp/gross-domestic-product)

## Espaço medido

| Componente | Bytes |
|---|---:|
| 24 planilhas de origem NIPA | 94.232.680 |
| 24 planilhas dos comunicados | 3.252.485 |
| Manifesto | 17.711 |
| Relações PostgreSQL do BEA e respectivos índices e TOAST | 122.880 |
| **Total lógico persistido** | **97.625.756** |

Antes da aquisição havia 921 GiB disponíveis no sistema de arquivos do laboratório e 7,8 GiB em `/tmp`. O diretório temporário de aquisição passou a ser o snapshot definitivo com 97.502.876 bytes lógicos. A reprodução criou uma cópia descartável desse snapshot. A relação temporária do carregador, medida em transação com as mesmas linhas, ocupou 57.344 bytes. Os contadores de arquivos temporários de trabalho permaneceram em 473 arquivos e 9.521.727.448 bytes antes e depois da publicação. O WAL global avançou 384.848 bytes durante a janela da publicação. O lote gerou 0 bytes de backups.

## Validação independente

A comparação leu o XML das planilhas NIPA com a biblioteca padrão do Python e verificou as 24 datas de divulgação e os níveis e taxas das 108 observações. As planilhas dos comunicados confirmaram as datas e as 108 taxas. A tabela de níveis dos comunicados cobre uma janela menor e confirmou 90 níveis na precisão de 0,1 bilhão. Os outros 18 níveis foram conferidos diretamente no XML do arquivo. O recorte termina em 27/03/2025 e o histórico começa em 2023 T1.

```bash
unshare -Urn .venv/bin/python tests/bea_acceptance.py
```

A suíte do BEA passou sem rede. A reprodução em volume descartável preservou as 108 observações e a repetição conservou o identificador e a data de publicação local. A suíte rejeitou um XLSX com checksum inválido e detectou alteração no nível armazenado. A consulta de acesso do dicionário e os quatro testes unitários dos geradores passaram. Os índices conferiram 150 desafios sintéticos e 56 reais, incluindo [BE01–BE04](../../challenges/real/README.md#macroeconomia--revisões-do-pib-real-do-bea).

A execução de `unshare -Urn .venv/bin/python tests/real_data_acceptance.py` passou com as 14 fontes reais e a validação dos oito domínios sintéticos instalados. O lote usou PostgreSQL 17.12 e `python-calamine` 0.10.0. [Operação das fontes reais](operations.md#verificar-as-fontes-instaladas)
