# Aceitação SDSS DR19 · BOSS diário da placa 015166

A aquisição de 27 de novembro de 2026 usou o Science Archive Server público por HTTPS, sem autenticação. O recorte preserva a redução `v6_1_3` do BOSS em Apache Point, para os MJDs 59250 e 59251. Um arquivo `spZbest` de cada noite permite catalogar a placa com 38,4 MB de entrada. O resumo diário `spAll` de toda a DR19 tem 985 MiB no índice oficial consultado. [Acesso DR19](https://www.sdss.org/dr19/data_access/get_data/) · [Pipeline BOSS](https://www.sdss.org/dr19/software/pipelines/boss/) · [Índice SAS](https://dev-mirror.sdss.org/sas/dr19/spectro/boss/redux/v6_1_3/)

O snapshot é `92460a5ddc1b6ecb82d25fd90efa8ebe7fc35f2fbac422946cf4af913fbf98e4`. O manifesto local registra os parâmetros do recorte, URLs, data de aquisição, cabeçalhos de revisão, tamanho e SHA-256 de cada um dos 37 arquivos. Os três índices de SHA-1 do provedor foram preservados e usados para verificar os dois catálogos e os 32 espectros. [Dicionário](sdss.md) · [Comandos de operação](operations.md)

| Arquivo oficial | Linhas de catálogo | Bytes | SHA-256 |
|---|---:|---:|---|
| [spZbest · MJD 59250](https://dr19.sdss.org/sas/dr19/spectro/boss/redux/v6_1_3/015166/v6_1_3/spZbest-015166-59250.fits) | 500 | 19.209.600 | `af40fd865e36e650e9bcc5c5fa98f2409280706286d6b7b9351934f47f3cd0b5` |
| [spZbest · MJD 59251](https://dr19.sdss.org/sas/dr19/spectro/boss/redux/v6_1_3/015166/v6_1_3/spZbest-015166-59251.fits) | 500 | 19.195.200 | `1dd925c6eeca1c7641252e092d1f1eaaa804523656c68f90259304d8f2917965` |
| [specLite · 59250](https://dr19.sdss.org/sas/dr19/spectro/boss/redux/v6_1_3/spectra/lite/015166/59250/) e [59251](https://dr19.sdss.org/sas/dr19/spectro/boss/redux/v6_1_3/spectra/lite/015166/59251/) | | 12.395.520 | Um checksum por FITS no manifesto |
| Índices SHA-1 | | 76.946 | Um checksum por índice no manifesto |
| **Total adquirido** | **1.000** | **50.877.266** | |

## Cobertura

- O piloto leu os dois `spZbest` e um `specLite`, confirmou os identificadores, os parâmetros de ajuste e a escala do fluxo. Os 500 identificadores de catálogo aparecem nas duas noites com o mesmo identificador SDSS. O catálogo inclui 104 ajustes com aviso na primeira noite e 113 na segunda.
- A seleção determinística ordenou os alvos científicos por identificador de catálogo. Incluiu quatro alvos de cada uma das três classes com ajuste sem aviso e classe estável nas duas noites, além de quatro alvos com aviso em apenas uma das noites. Mantiveram-se os dois `specLite` de cada alvo selecionado.
- Os 32 espectros vinculados têm 148.736 amostras na grade observada de aproximadamente 3.567 a 10.399 Å. Há 831 amostras com variância inversa zero e 56.386 com ao menos um bit em `OR_MASK`. As contagens podem se sobrepor. Um mesmo ajuste sem aviso pode ter partes do espectro sem amostras aproveitáveis sob um critério mais estrito.
- O recorte sustenta comparações pareadas e exercícios de qualidade e sinal. Ele cobre uma placa e uma amostra intencional de alvos. As frequências da amostra dependem da regra de seleção.

## Espaço

| Componente | Bytes |
|---|---:|
| Snapshot bruto e manifesto | 50.892.692 |
| Catálogo Parquet | 28.110 |
| Ponteiro local | 65 |
| **Persistência adicional em `data/sdss/`** | **50.920.867** |
| Piloto temporário dos dois catálogos e um espectro | 38.787.840 |

A aquisição usou um diretório temporário no destino e promoveu os mesmos arquivos por renomeação. A preparação gravou um Parquet de 28.110 bytes antes da publicação local. A reprodução de teste usou uma cópia temporária do snapshot. A escrita do SDSS ficou no sistema de arquivos e gerou zero bytes de WAL e de backups do PostgreSQL. Os dados de estudo totalizaram cerca de **4,21 GB** somando `data/` e `pg_database_size` do banco `sql_lab`.

## Verificações

O preparador confere a identidade do snapshot, a procedência e os checksums, cruza cada entrada da amostra com os metadados `SPALL`, verifica rótulos das unidades, ordenação da grade, pesos e valores finitos nas amostras com peso positivo. Antes de apontar para o recorte, compara todas as linhas do Parquet com os catálogos FITS. O arquivo publicado tem SHA-256 `e3e565a4f61879b3ae83d30844fed7ba4771e5d26cbee43bb26416e3818aac1b`.

O teste independente comparou contagens por noite, tipo, classe e aviso, usando a leitura tabular dos FITS e uma consulta no DuckDB. Também conferiu o vínculo dos espectros e a cobertura necessária aos quatro enunciados. A preparação em um diretório descartável reproduziu o Parquet byte a byte, a repetição preservou o ponteiro, e um índice SHA-1 divergente foi rejeitado com a versão válida ainda acessível. A validação rodou com a rede externa isolada por `unshare -Urn`, com Python 3.13.15, DuckDB 2.0.1 e Astropy 8.0.3. [Suíte de aceitação](../../tests/real_data_acceptance.py) · [Desafios SDSS](../../challenges/real/README.md#astronomia--sdss-dr19)

A suíte integrada passou na mesma execução offline com ComCat, NYC TLC, Argo, EIA-930 e os oito domínios sintéticos no ambiente de estudo. Os quatro testes unitários dos geradores também passaram. O laboratório chegou a **170 desafios**, com 150 sintéticos e 20 reais. [Como repetir a aceitação](operations.md#verificar-as-fontes-instaladas)
