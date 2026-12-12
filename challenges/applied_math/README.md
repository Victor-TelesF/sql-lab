# Matemática aplicada · Pré-cálculo no SQL Lab

Que deslocamento sugere o movimento próprio de uma fonte Gaia? Quantas partidas de cada porte explicam a capacidade de transporte de um dia? Estes 36 exercícios partem das medições e dos registros já disponíveis no SQL Lab. Em cada um, uma consulta separa os números de entrada e a matemática é feita com eles, no caderno ou com funções próprias.

## Como estudar

Cada enunciado tem três etapas.

1. **Dados** · Escreva a consulta que extrai os valores de entrada segundo as regras do enunciado. O ponto de controle diz quantos valores esperar e em que unidade. Guarde a consulta e a tabela de entrada.
2. **Matemática** · Resolva as questões a partir dessa tabela e mostre o desenvolvimento. No modo **Caderno**, faça as contas no papel, com calculadora científica. No modo **Caderno e função própria**, escreva funções suas para os passos repetitivos e confira cada uma com um caso resolvido à mão. Não use rotinas prontas de ajuste, interpolação, busca de raízes ou resolução de sistemas.
3. **Conferência** · Confronte o resultado com um valor reservado, recalcule-o com uma consulta ou refaça a conta por outro caminho.

Na etapa de dados, use PostgreSQL, DuckDB ou os arquivos científicos do recorte. Os gráficos podem ser feitos à mão ou em código.

Guarde tentativas, consultas, gráficos e soluções pessoais em `workspace/applied_math/`, na raiz do repositório. Em um checkout novo, crie a pasta ao salvar sua primeira tentativa. Para localizar o banco e os arquivos científicos, consulte o [guia do SQL Lab](../../README.md) e as [instruções de acesso aos recortes](../../docs/datasets/operations.md).

## Percurso de estudo

Para uma primeira passagem, faça os **14 de Fundamentos** na ordem do catálogo. Retome os temas nos **14 de nível Intermediário**, que combinam representações e leituras independentes. Nos **8 de nível Avançado**, justifique as hipóteses do modelo e investigue se os dados permitem uma resposta única. Também é possível seguir um tema por vez.

| Tema | Faixa | Exercícios |
|---|---|---:|
| [Domínio, imagem, composição e funções inversas](01_functions/README.md) | AM01–AM03 | 3 |
| [Funções afins, quadráticas e polinomiais](02_polynomials/README.md) | AM04–AM08 | 5 |
| [Funções exponenciais e logarítmicas](03_exponential_logarithmic/README.md) | AM09–AM13 | 5 |
| [Geometria e relações métricas](04_geometry/README.md) | AM14–AM16 | 3 |
| [Trigonometria e funções periódicas](05_trigonometry/README.md) | AM17–AM24 | 8 |
| [Sistemas lineares, matrizes e determinantes](06_linear_algebra/README.md) | AM25–AM30 | 6 |
| [Cálculo, estatística e ajuste de modelos](07_calculus_statistics/README.md) | AM31–AM36 | 6 |

## Catálogo

| ID | Enunciado | Domínio | Assunto | Dificuldade | Modo |
|---|---|---|---|---|---|
| AM01 | [Em quais dias a chuva foi medida em Belém?](01_functions/am01.md) | Meteorologia · GHCN-Daily | Domínio observado e imagem discreta | Fundamentos | Caderno |
| AM02 | [O mesmo orçamento em três datas](01_functions/am02.md) | Preços · CPI-U | Composição e reversibilidade | Fundamentos | Caderno |
| AM03 | [A que pressão a água tinha essa temperatura?](01_functions/am03.md) | Oceanografia · Argo | Inversão local de um perfil | Intermediário | Caderno e função própria |
| AM04 | [Quanto do percurso ainda falta?](02_polynomials/am04.md) | Logística sintética | Reta, coeficientes e zero | Fundamentos | Caderno |
| AM05 | [Quantas unidades pagam a abertura da banca?](02_polynomials/am05.md) | Comércio sintético | Ponto de equilíbrio e domínio inteiro | Fundamentos | Caderno |
| AM06 | [O pico solar caiu entre duas leituras?](02_polynomials/am06.md) | Energia elétrica · OPSD | Vértice e interpolação quadrática | Intermediário | Caderno |
| AM07 | [Uma camada da mesma espessura em dois mundos](02_polynomials/am07.md) | Astronomia · Exoplanetas | Escala cúbica e diferenças de volumes | Intermediário | Caderno |
| AM08 | [Qual desconto está embutido na oferta?](02_polynomials/am08.md) | Finanças sintéticas | Polinômio de desconto e raiz admissível | Avançado | Caderno e função própria |
| AM09 | [Uma taxa para vinte anos de população](03_exponential_logarithmic/am09.md) | Demografia · WDI | Crescimento por fator anual constante | Fundamentos | Caderno |
| AM10 | [O espaçamento entre as cores de um espectro](03_exponential_logarithmic/am10.md) | Astronomia · SDSS | Escala logarítmica e razão entre comprimentos | Fundamentos | Caderno |
| AM11 | [O que uma diferença de magnitudes representa?](03_exponential_logarithmic/am11.md) | Sismologia · ComCat | Diferenças de logaritmos e razões físicas | Intermediário | Caderno |
| AM12 | [Quanto vale receber mais tarde?](03_exponential_logarithmic/am12.md) | Finanças sintéticas | Decaimento e horizonte de desconto | Intermediário | Caderno |
| AM13 | [Que patamar a queda da carga sugere?](03_exponential_logarithmic/am13.md) | Energia elétrica · OPSD | Decaimento até um patamar desconhecido | Avançado | Caderno |
| AM14 | [Quanto uma fonte Gaia se desloca no plano do céu?](04_geometry/am14.md) | Astronomia · Gaia | Triângulo retângulo e deslocamento angular | Fundamentos | Caderno |
| AM15 | [O ponto mais próximo do epicentro](04_geometry/am15.md) | Sismologia · ComCat | Altura e projeções na hipotenusa | Intermediário | Caderno |
| AM16 | [Duas células de dois graus têm a mesma largura?](04_geometry/am16.md) | Oceanografia · ICOADS | Arcos de paralelo e de meridiano | Intermediário | Caderno |
| AM17 | [Em que parte da órbita estamos?](05_trigonometry/am17.md) | Astronomia · Exoplanetas | Voltas, graus, radianos e frequência | Fundamentos | Caderno |
| AM18 | [Que rumo tem a corrente?](05_trigonometry/am18.md) | Oceanografia sintética | Funções trigonométricas inversas e quadrantes | Fundamentos | Caderno |
| AM19 | [Quando ocorre a mínima do dia?](05_trigonometry/am19.md) | Meteorologia sintética | Amplitude, linha média e fase diária | Fundamentos | Caderno |
| AM20 | [Quanta deriva produz um metro de avanço?](05_trigonometry/am20.md) | Oceanografia sintética | Tangente, secante, cossecante e cotangente | Intermediário | Caderno |
| AM21 | [Quanto a maré se atrasa rio adentro?](05_trigonometry/am21.md) | Oceanografia sintética | Período, frequência e defasagem | Intermediário | Caderno e função própria |
| AM22 | [Uma separação no céu muda com o meridiano?](05_trigonometry/am22.md) | Astronomia · SDSS | Seno, cosseno e identidades na esfera | Intermediário | Caderno |
| AM23 | [Em que parte do ano a superfície supera o limiar?](05_trigonometry/am23.md) | Oceanografia · ICOADS | Modelo sazonal, fase e cruzamentos inversos | Avançado | Caderno |
| AM24 | [Quando dois planetas voltam à mesma direção?](05_trigonometry/am24.md) | Astronomia · Exoplanetas | Fase relativa e janelas de alinhamento | Avançado | Caderno |
| AM25 | [Como dividir um lote entre duas réplicas?](06_linear_algebra/am25.md) | Infraestrutura sintética | Taxas somadas, sistema 2×2 e determinante | Fundamentos | Caderno |
| AM26 | [Um quadro de geração para duas horas](06_linear_algebra/am26.md) | Energia elétrica · OPSD | Soma de matrizes e totais por zona e fonte | Fundamentos | Caderno |
| AM27 | [Quantas partidas eram de cada porte?](06_linear_algebra/am27.md) | Logística sintética | Sistema de duas incógnitas e determinante | Intermediário | Caderno |
| AM28 | [Duas reservas revelam quantas réplicas existem?](06_linear_algebra/am28.md) | Infraestrutura sintética | Sistemas indeterminados e impossíveis | Intermediário | Caderno |
| AM29 | [O que três saldos revelam sobre uma rede?](06_linear_algebra/am29.md) | Energia elétrica · EIA-930 | Dependência linear e circulação em um ciclo | Avançado | Caderno |
| AM30 | [Dá para reconstituir as quantidades pelo comprovante?](06_linear_algebra/am30.md) | Comércio sintético | Problema inverso e determinante de ordem três | Avançado | Caderno |
| AM31 | [Em que dia a chuva acumulada de Belém chegou à metade do ano?](07_calculus_statistics/am31.md) | Meteorologia · GHCN-Daily | Função acumulada e inversão | Fundamentos | Caderno |
| AM32 | [Que reta resume a chuva anual de Belém?](07_calculus_statistics/am32.md) | Meteorologia · GHCN-Daily | Mínimos quadrados e extrapolação | Fundamentos | Caderno e função própria |
| AM33 | [Quando a chuva mensal de Belém muda mais depressa?](07_calculus_statistics/am33.md) | Meteorologia · GHCN-Daily | Curva periódica e taxa de variação | Intermediário | Caderno e função própria |
| AM34 | [Quanto dura uma sequência seca em Teresina?](07_calculus_statistics/am34.md) | Meteorologia · GHCN-Daily | Decaimento geométrico e logaritmos | Intermediário | Caderno e função própria |
| AM35 | [Que chuva de um dia se espera uma vez por século?](07_calculus_statistics/am35.md) | Meteorologia · GHCN-Daily | Período de retorno e extremos | Avançado | Caderno e função própria |
| AM36 | [A que distância duas estações deixam de compartilhar a chuva?](07_calculus_statistics/am36.md) | Meteorologia · GHCN-Daily Brasil | Correlação, distância e decaimento exponencial | Avançado | Caderno e função própria |

## Dicionários de dados

- Os seis domínios sintéticos usam o mesmo dicionário, com uma seção para cada cenário. [Comércio](../../docs/data-dictionary.md#comércio) · [Finanças](../../docs/data-dictionary.md#finanças-e-economia) · [Logística](../../docs/data-dictionary.md#logística-e-operações) · [Infraestrutura](../../docs/data-dictionary.md#infraestrutura-computacional) · [Meteorologia](../../docs/data-dictionary.md#meteorologia) · [Oceanografia](../../docs/data-dictionary.md#oceanografia)
- Para perfis, grades e medições de superfície, consulte [Core Argo](../../docs/datasets/argo.md), [ICOADS](../../docs/datasets/icoads.md) e [GHCN-Daily](../../docs/datasets/ghcn.md).
- Os recortes de astronomia cobrem direções no céu, espectros e planetas. [Gaia DR3](../../docs/datasets/gaia.md) · [SDSS DR19](../../docs/datasets/sdss.md) · [NASA Exoplanet Archive](../../docs/datasets/exoplanets.md)
- As séries econômicas e elétricas têm unidades e referências temporais próprias. [CPI-U](../../docs/datasets/bls-cpi.md) · [World Development Indicators](../../docs/datasets/world-bank.md) · [OPSD](../../docs/datasets/opsd.md) · [EIA-930](../../docs/datasets/eia930.md)
- O catálogo sísmico documenta a localização e a escala de cada evento. A calibração de magnitude de momento do AM11 segue a convenção Mww. [ComCat](../../docs/datasets/comcat.md) · [Definições de magnitude do USGS](https://www.usgs.gov/programs/earthquake-hazards/magnitude-types)

## Como conferir uma resposta

Registre a fonte, o recorte e as unidades ao lado do resultado. Para dados sintéticos, anote o perfil e a semente usados. Em observações reais, identifique também o tratamento das ausências, dos indicadores de qualidade e dos arredondamentos que afetam a pergunta.

Escolha uma conferência que poderia revelar um erro. Uma conversão admite o caminho de volta. Uma curva pode ser confrontada com uma observação reservada. Um boletim reconstituído deve reproduzir os totais de origem. Quando uma resposta for impossível ou houver várias, mostre qual condição provocou isso. Indique no gráfico ou no texto onde acabam as observações e onde começa a hipótese do modelo.
