# Piloto do ALFRED · 28 de novembro de 2026

O ALFRED retornou **128 observações** em dez CSVs, com revisões em **sete meses** da taxa de desemprego e **cinco trimestres** do PIB real dos Estados Unidos. A leitura dos CSVs foi conferida offline em diretório temporário. A instalação no SQL Lab ficou pendente por causa dos termos de incorporação em bases. [ALFRED · Federal Reserve Bank of St. Louis](https://alfred.stlouisfed.org/) · [Termos do serviço](https://fred.stlouisfed.org/legal/terms/)

## Séries e datas

| Série | Fonte primária | Unidade | Período solicitado |
|---|---|---|---|
| UNRATE | U.S. Bureau of Labor Statistics, Current Population Survey | Percentual da força de trabalho, com ajuste sazonal | Janeiro de 2023 a dezembro de 2024, mensal. [Metadados](https://fred.stlouisfed.org/series/UNRATE) |
| GDPC1 | U.S. Bureau of Economic Analysis, National Income and Product Accounts | Bilhões de dólares encadeados de 2017, a taxa anual com ajuste sazonal | Primeiro trimestre de 2023 ao quarto trimestre de 2024. [Metadados](https://fred.stlouisfed.org/series/GDPC1) |

Cada CSV representa o retrato de uma série na data consultada. O campo `observation_date` identifica o início do mês ou trimestre medido. A data no cabeçalho da coluna de valores identifica a data de corte da consulta. Uma diferença entre dois retratos estabelece que o valor mudou entre essas consultas, mas a data exata da revisão requer uma fonte com as datas de divulgação. Um período que entra no recorte entre dois retratos conta como recém-disponível, separado das mudanças em períodos já presentes. [Semântica das datas e dos formatos](https://alfred.stlouisfed.org/help/downloaddata)

## Aquisição e integridade

As dez requisições HTTPS ao exportador de gráfico `/graph/alfredgraph.csv` retornaram HTTP 200 com CSV, sem chave nem conta. Cada requisição usou `id` para a série, `cosd=2023-01-01`, `coed=2024-12-01` para UNRATE ou `coed=2024-10-01` para GDPC1, e um único `vintage_date` por arquivo. Foram consultados os valores em nível nas frequências nativas. [Download oficial de UNRATE](https://alfred.stlouisfed.org/series/downloaddata?seid=UNRATE) · [Download oficial de GDPC1](https://alfred.stlouisfed.org/series/downloaddata?seid=GDPC1)

| Série | Data de corte | Último período disponível | Linhas | Revisadas desde o corte anterior | Bytes | SHA-256 |
|---|---|---|---:|---:|---:|---|
| UNRATE | 2024-04-01 | 2024-02 | 14 | | 243 | `55bc55d80a4335de8920f77cff52089ad092f2b996bf7ac0eef795fea8709c3d` |
| UNRATE | 2024-07-01 | 2024-05 | 17 | 0 | 288 | `2013e6415fde1310bbab416a550438524c65d1681ce39a1e520c3b2d857515bd` |
| UNRATE | 2024-10-01 | 2024-08 | 20 | 0 | 333 | `b493a0f1b0f70fee7e4b8c88b9a4594b54ec982506855ebec8d7470b539d2fa7` |
| UNRATE | 2025-01-01 | 2024-11 | 23 | 0 | 378 | `2b73ef94260e4864a2b0c149d6edb564d363e0707f4ea3b1e678d5808a6f1a3d` |
| UNRATE | 2025-04-01 | 2024-12 | 24 | 7 | 393 | `31155b377d02f16a87467a386a060075142b6065cc2bc26411a29163ffc39950` |
| GDPC1 | 2024-04-01 | 2023 T4 | 4 | | 116 | `1e4e40d9c479b66f48ec08abe0a35d3a87677af045f10d7505085f863e0c027b` |
| GDPC1 | 2024-07-01 | 2024 T1 | 5 | 0 | 137 | `9ff91db071b0a273639ef8861518f42600b37fc3cb2c81a0db7a188aafce02f2` |
| GDPC1 | 2024-10-01 | 2024 T2 | 6 | 5 | 158 | `d4e654d971b0644b3b72280aef0bc711987e5bf75ca7b1cfdff06d1da4d36eb7` |
| GDPC1 | 2025-01-01 | 2024 T3 | 7 | 0 | 179 | `7eb6f9ba9a86b3b663f0d92bccff96ffdd7c8b04182715c41fe1df389467a050` |
| GDPC1 | 2025-04-01 | 2024 T4 | 8 | 0 | 200 | `803701251445b11dc77189f8118e43a8729fb8af753646b378db40e25eebc572` |

Os dez CSVs somaram **2.425 bytes lógicos** e ocuparam **40.960 bytes** em blocos do sistema de arquivos temporário. Havia 921 GiB disponíveis no sistema de arquivos do projeto e 7,8 GiB em `/tmp`. O piloto gerou zero bytes de base persistida, WAL e backups.

## Conferência e limites

- A leitura com `csv` e `Decimal` em namespace sem rede confirmou a série e a data no cabeçalho de cada arquivo, a sequência mensal ou trimestral sem lacunas internas, datas de observação anteriores às datas de corte, valores finitos e ausência de duplicatas dentro de cada retrato. Uma leitura separada com `awk` confirmou as contagens, a ausência de marcadores de dados faltantes e os totais de períodos revisados.
- As duas revisões da taxa de desemprego referentes a 2024 coincidem com os meses e sentidos identificados pelo BLS na tabela A do boletim de 10/01/2025. As outras cinco mudanças de UNRATE no piloto correspondem a meses de 2023. [Boletim original do BLS](https://www.bls.gov/news.release/archives/empsit_01102025.htm)
- O nível do PIB real de 2024 T3 consultado em 01/01/2025 coincide, na precisão publicada, com a terceira estimativa da tabela 3 de 19/12/2024. A rodada de outubro de 2024 incorpora a atualização anual divulgada em setembro. [Terceira estimativa de 2024 T3](https://www.bea.gov/sites/default/files/2024-12/gdp3q24-3rd.pdf) · [Atualização anual de setembro](https://www.bea.gov/news/2024/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-0)

As duas séries estão marcadas como *Public Domain: Citation Requested* no FRED. A licença geral permite o download para estudo pessoal, com atribuição. A seção *Prohibitions for FRED® Services and FRED® Content*, item (p), exige consentimento escrito prévio para arquivar ou incorporar conteúdo do serviço a uma base. A etiqueta das séries convive com essas condições de acesso. A leitura offline validou o piloto temporário. A instalação, a reprodução de uma carga persistente e os desafios dependem de uma rota de aquisição com termos compatíveis. [Termos aplicáveis ao ALFRED](https://fred.stlouisfed.org/legal/terms/#prohibitions-for-fred-services-and-fred-content)

O arquivo histórico do BEA é um candidato para manter o objetivo de estudar revisões do PIB com dados do produtor. A política do BEA indica domínio público para as informações de seu site, salvo indicação em contrário. A cobertura, a unidade e as condições do produto específico ainda precisam de conferência. [Arquivo e histórico de estimativas do BEA](https://www.bea.gov/data/gdp/gross-domestic-product) · [Política de uso do BEA](https://www.bea.gov/help/faq/147)
