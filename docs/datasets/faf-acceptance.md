# Aceitação do Freight Analysis Framework · 28 de novembro de 2026

O recorte inclui os **62.794 fluxos estimados** da base regional FAF6.0 de 2022 em que a região Detroit–Warren–Ann Arbor, Michigan, é uma das pontas do trecho nos EUA. Há 134 zonas nacionais em cada sentido, 267 pares direcionais, oito regiões estrangeiras tanto na origem de importações quanto no destino de exportações, 42 mercadorias e sete modos no trecho doméstico. [Dicionário e acesso offline](faf.md) · [Guia do BTS](https://faf.ornl.gov/faf6/data/FAF6%20User%20Guide.pdf)

| Tipo de fluxo | Registros | Pares direcionais no trecho dos EUA | Peso em milhares de toneladas curtas | Valor em milhões de US$ de 2022 |
|---|---:|---:|---:|---:|
| Doméstico | 12.678 | 267 | 210.704,367276 | 483.640,662039 |
| Importação | 26.074 | 233 | 70.621,521086 | 200.904,702584 |
| Exportação | 24.042 | 220 | 66.819,966085 | 180.582,097977 |
| **Total** | **62.794** | **267 distintos** | **348.145,854447** | **865.127,462600** |

Os fluxos inteiramente domésticos cobrem as 133 zonas parceiras em cada sentido e movimentos internos a Detroit. Há 42 mercadorias nas entradas de outras zonas, 39 nas saídas e 40 nos movimentos domésticos internos. Importações e exportações apresentam tanto combinações que mantêm o modo entre os trechos quanto combinações que mudam de modo. Todos os pesos são positivos e nove registros preservam valor estimado zero. Isso sustenta os quatro enunciados do lote. [Desafios FF01–FF04](../../challenges/real/README.md#logística-de-cargas--freight-analysis-framework)

## Acesso, procedência e espaço

O download regional no portal ORNL anunciou 20.861.180 bytes e o estadual anunciou 6.823.123 bytes. O piloto concluiu a transferência regional pelo arquivo oficial da National Transportation Library e confirmou 1.921.887 linhas de dados no CSV nacional. O recorte usa a versão regional, com o ZIP e o guia retidos integralmente. A edição estadual fica fora da instalação. O registro oficial identifica a licença CC0 1.0. [Distribuição BTS](https://www.bts.gov/faf) · [Registro ROSA P](https://rosap.ntl.bts.gov/view/dot/92758) · [Metadados da licença](https://rosap.ntl.bts.gov/view/dot/92758/dot_92758_DS1.json)

O snapshot `b5c31c9b72ddef5e5ced525d7632d085905229722b694d4959019f07a4e9f318` foi adquirido em 28/11/2026 às 13h02 no horário de Fortaleza. O manifesto registra versão, ano, filtro de origem ou destino doméstico igual a `261`, URLs, tamanhos, checksums e cabeçalhos disponíveis.

| Componente | Bytes | SHA-256 |
|---|---:|---|
| ZIP regional, com CSV e metadados | 20.861.180 | `5322ca3ac1b1fd07d522bc00382a90c47261f80a3af52a4f6bcfbc7a6a503e29` |
| Guia oficial em PDF | 319.526 | `5eff1c921f56f5f130848834164ba107a5e50af121178f99bf2f4346b591d706` |
| Parquet com 11 campos | 474.825 | `27413d344a25dd7221de0a9aa5db6f732c37e157f035f84f6b17210c47ff234c` |
| Manifesto e ponteiro | 983 | |
| **Total lógico persistido** | **21.656.514** | |

Antes da aquisição havia 921 GiB disponíveis no sistema de arquivos do laboratório e 7,8 GiB em `/tmp`. As transferências do piloto usaram 22.409.506 bytes em `/tmp`, incluindo a transferência parcial da ORNL. Cada preparação ou validação extrai temporariamente o CSV de 76.414.171 bytes. A preparação escreve um Parquet candidato de 474.825 bytes no sistema de arquivos de destino. A reprodução e os testes de falha usam cópias em diretórios descartáveis. As medidas são de arquivos, com memória de processo fora da medição. A carga FAF gerou 0 bytes de WAL PostgreSQL e 0 bytes de backups.

## Validação independente

O DuckDB 2.0.1 tipou o CSV e gravou o Parquet. A conferência independente percorreu o CSV nacional com o leitor do Python, aplicou o recorte e comparou os 11 campos de todos os registros, inclusive a multiplicidade de linhas, com a view local. Conferiu também unidades com os metadados, distribuição por tipo de fluxo, preenchimento dos campos estrangeiros e cobertura dos enunciados.

```bash
unshare -Urn .venv/bin/python tests/faf_acceptance.py
```

O teste reproduz o Parquet em diretório descartável, verifica a repetição e a preservação do ponteiro, rejeita um ZIP modificado com manifesto próprio e detecta um Parquet com valores alterados e a mesma contagem de registros. O exemplo de consulta do dicionário foi executado no mesmo tipo de namespace sem rede.

A suíte integrada passou com `unshare -Urn .venv/bin/python tests/real_data_acceptance.py`. Ela verificou as 12 fontes reais instaladas, os oito domínios sintéticos e os caminhos de falha em ambientes descartáveis. Os quatro testes unitários dos geradores passaram. Os índices conferiram 150 desafios sintéticos e 48 reais. [Comandos de operação](operations.md#verificar-as-fontes-instaladas)

O produto oferece estimativas anuais por região e categoria. As conclusões deste lote restringem-se aos fluxos com ponta doméstica na zona 261 em 2022. Distâncias, itinerários e tonelada-milha ficam fora do recorte. [Limites do FAF](https://www.bts.gov/faf/faqs)
