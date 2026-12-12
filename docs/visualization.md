# Visualização no SQL Lab

`ChartBuilder` desenha dados preparados e avalia funções fornecidas pelo estudante. Ele devolve `(Figure, Axes)` do Matplotlib, inclusive quando recebe um eixo existente. A preparação dos dados, o ajuste de modelos e a interpretação continuam no script ou no notebook. A interface adapta o módulo compartilhado do Nexus-Cloud. [Código de referência](https://github.com/Victor-TelesF/Nexus-Cloud/blob/468eae4733be21d9c24b4083a84b2cba96f44502/dashboards/charts.py)

## Instalação e importação

Na raiz do SQL Lab, sincronize o ambiente Python 3.13. Use `--inexact` para conservar extras que já estejam no ambiente.

```bash
uv sync --locked --inexact
```

No VS Code, selecione `.venv/bin/python` como interpretador para scripts e como kernel Python para notebooks e para a Python Interactive Window. Em WSL2, abra o checkout pela extensão WSL e selecione a `.venv` do Linux. A instalação editável permite importar a partir de um subdiretório como `workspace/applied_math/`. Para um script ou uma sessão no terminal, use `uv run --locked python` com o arquivo correspondente ou sem argumentos para abrir o REPL. O projeto requer Matplotlib 3.11 ou superior para as escalas não lineares em 3D. [Escalas em 3D](https://matplotlib.org/stable/gallery/mplot3d/scales3d.html)

Execute esta preparação uma vez. Os exemplos a seguir usam essas variáveis e dados pequenos que podem ser reproduzidos offline.

```python
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl

from sql_lab_tools.visualization import ChartBuilder, ChartStyle

charts = ChartBuilder()
x = np.arange(5)
y = np.array([2, 3, 2, 5, 6])
sample = np.array([1, 2, 2, 3, 4, 4, 5])
frame = pd.DataFrame({"tempo": x, "medida": y, "referencia": [1, 2, 3, 4, 5]})
groups = pl.DataFrame({
    "tempo": [0, 1, 2, 3],
    "medida": [2, 4, 3, 7],
    "grupo": ["A", "B", "A", "B"],
})
gx = np.linspace(-2, 2, 20)
gy = np.linspace(-1, 1, 15)
xx, yy = np.meshgrid(gx, gy)
zz = xx**2 + yy**2
```

## ChartStyle e opções comuns

`ChartStyle(figsize=(10, 5), dpi=100, layout="none", palette="tab10", cmap=None, font_size=10, theme="default", grid=True, grid_minor=False, grid_axis="both", grid_alpha=0.3)`

| Opções | Efeito |
|---|---|
| `figsize`, `dpi`, `layout` | Tamanho em polegadas, resolução e layout de figuras novas. Use `"constrained"`, `"compressed"`, `"tight"` ou `"none"`. |
| `palette`, `cmap` | Ciclo de cores categóricas e mapa de cores para artistas com escala. A paleta aceita um mapa do registro do Matplotlib ou uma tupla de cores. Mapas contínuos usados como paleta fornecem dez cores. |
| `theme`, `font_size` | Use `"default"` para as cores correntes ou escolha `"light"` ou `"dark"`. O tema é aplicado localmente e a fonte é dada em pontos. |
| `grid`, `grid_minor`, `grid_axis`, `grid_alpha` | Ativação das grades, eixos e opacidade. Em 3D vale o controle geral `grid`. |

Passe o estilo a `ChartBuilder(style)` ou substitua-o para uma chamada com `style=`. Um eixo existente conserva o ciclo de cores corrente, salvo quando recebe `style=` explicitamente. Use a própria figura existente para configurar tamanho, DPI, layout e cor de fundo.

```python
dark = ChartStyle(figsize=(7, 4), dpi=140, layout="constrained",
                  theme="dark", palette=("orange", "cyan"), grid_minor=True)
fig, ax = charts.line(x=x, y=y, style=dark, title="Série de exemplo")
```

Todos os métodos aceitam `**options`. As opções abaixo são consumidas pelo módulo, e as demais seguem para o método nativo indicado em cada seção.

| Opções comuns | Uso |
|---|---|
| `ax`, `style` | Use um eixo cartesiano, polar ou 3D compatível. O retorno sempre contém a figura raiz e o eixo desenhado. |
| `title`, `xlabel`, `ylabel`, `zlabel` | Textos do título e dos eixos. Z requer projeção 3D. |
| `xlim`, `ylim`, `zlim` | Pares de limites na unidade original do eixo. No polar, X é o ângulo em radianos e Y é o raio. |
| `xscale`, `yscale`, `zscale` | Nome da escala como `"linear"`, `"log"` ou `"symlog"`, ou dicionário com `value` e parâmetros do Matplotlib. Escala logarítmica requer valores positivos no eixo. O ângulo polar usa escala linear. |
| `aspect`, `box_aspect` | Razão de aspecto nativa do eixo e proporção física `(x, y, z)` da caixa 3D. |
| `xformatter`, `yformatter`, `zformatter` | `Formatter`, função `(valor, posição)` ou texto de formatação como `"{x:.1f}"`. |
| `scientific` | `"x"`, `"y"`, `"z"` ou `"both"` para X e Y. Requer os formatadores numéricos lineares padrão nos eixos escolhidos. |
| `origin`, `hlines`, `vlines` | Em cartesianos 2D, destaque os eixos em zero com `origin=True` e forneça sequências de posições para as referências. A origem requer escala que represente zero. |
| `annotations` | Sequência de dicionários com os argumentos de `Axes.annotate`, incluindo `text` e `xy`. Em 3D, use `ax.text(x, y, z, texto)` para anotar em coordenadas do espaço. |
| `legend`, `legend_options` | Ative a legenda de artistas com rótulos e configure posição, título e outras opções de `Axes.legend`. |
| `colorbar`, `colorbar_options` | Adicione uma barra a gráficos com escala de cor, com opções de `Figure.colorbar`, como `label` e `orientation`. |
| `elev`, `azim`, `roll`, `proj_type` | Ângulos em graus e projeção 3D `"ortho"` ou `"persp"`. Ângulos omitidos conservam o valor corrente. |

## Dados de entrada

Nos métodos com `data=None`, passe um DataFrame Pandas ou Polars materializado e nomes de colunas, ou forneça as séries diretamente pelos argumentos nomeados. Uma série pode ser uma Series Pandas ou Polars, um Index Pandas, um array NumPy ou uma sequência. Os eixos X analíticos aceitam categorias de texto e datas compatíveis com o Matplotlib. Os métodos de grades identificam as colunas como posições de X e as linhas como posições de Y.

As entradas são lidas na ordem recebida. As estatísticas e os campos vetoriais exigem dados finitos, com a exceção das lacunas de `streamplot`. Gráficos de linhas, barras e regiões que aceitam lacunas, bem como mapas de calor e superfícies, representam `NaN`, nulos e máscaras como ausências nas posições correspondentes. As seções indicam os argumentos que aceitam lacunas. Esses gráficos exigem algum valor finito e rejeitam infinitos nas entradas observadas. A avaliação de funções converte seus resultados indefinidos em lacunas. Opções nativas como limites, máscaras explícitas e escala logarítmica também podem restringir o que é mostrado.

### PostgreSQL, DuckDB e Polars lazy

Selecione colunas, recorte as linhas e materialize a seleção antes do gráfico. Com Psycopg, execute uma consulta delimitada e passe as linhas retornadas a `pd.DataFrame.from_records`. Com DuckDB, selecione e ordene na relação e chame `.df()` para obter um Pandas DataFrame. Em Polars, faça `select` e o recorte no LazyFrame antes de chamar `collect()`. O módulo recebe os resultados já materializados.

```python
import duckdb

with duckdb.connect(":memory:") as connection:
    materialized = connection.sql("""
        SELECT passo, medida
        FROM (VALUES (0, 2), (1, 4), (2, 3)) AS exemplo(passo, medida)
        ORDER BY passo
    """).df()
fig, ax = charts.line(materialized, x="passo", y="medida")

# Substitua as tuplas por conn.execute(consulta, parametros).fetchall().
rows = [(0, 2.0), (1, 4.0), (2, 3.0)]
prepared = pd.DataFrame.from_records(rows, columns=["passo", "medida"])
fig, ax = charts.scatter(prepared, x="passo", y="medida")

selected = groups.lazy().filter(pl.col("grupo") == "A").select("tempo", "medida").collect()
fig, ax = charts.line(selected, x="tempo", y="medida")
```

## Gráficos analíticos

Cada assinatura abaixo retorna `tuple[Figure, Axes]` e aceita as opções comuns.

### line

`line(data=None, *, x, y, labels=None, **options)`

Desenha séries usando `Axes.plot`. Informe X e uma ou mais séries Y alinhadas. Com DataFrame, use um nome ou uma sequência de nomes em `y`. Com arrays, uma matriz de Y tem uma série por linha. `labels` substitui os rótulos inferidos. Y aceita lacunas e a ordem fornecida determina as conexões.

```python
fig, ax = charts.line(x=x, y=y)
fig, ax = charts.line(frame, x="tempo", y=["medida", "referencia"],
                      labels=["Medição", "Referência"], legend=True, marker="o")
```

### bar

`bar(data=None, *, x, y, horizontal=False, **options)`

Compara categorias ou posições X e medidas Y alinhadas. Y aceita lacunas. `horizontal` seleciona `Axes.barh` e troca a orientação de categorias e valores. Coordenadas categóricas repetidas sobrepõem as barras.

```python
fig, ax = charts.bar(x=["A", "B", "C"], y=[4, 2, 5])
fig, ax = charts.bar(x=["A", "B", "C"], y=[4, 2, 5],
                     horizontal=True, height=0.5, color="teal", xlabel="Quantidade")
```

### scatter

`scatter(data=None, *, x, y, hue=None, palette=None, **options)`

Desenha observações alinhadas com `Axes.scatter`. O argumento opcional `hue` colore grupos por ordem de aparição e ativa a legenda por padrão. Use `palette` com nome de mapa, sequência ou mapeamento por grupo. Para cor contínua passe `c` com um escalar por ponto e dispense `hue`. O tamanho dos pontos é dado em pontos quadrados por `s`.

```python
fig, ax = charts.scatter(x=x, y=y)
fig, ax = charts.scatter(groups, x="tempo", y="medida", hue="grupo",
                         palette={"A": "teal", "B": "orange"}, s=45, alpha=0.8)
fig, ax = charts.scatter(x=x, y=y, c=y, cmap="plasma", colorbar=True)
```

### errorbar

`errorbar(data=None, *, x, y, xerr=None, yerr=None, **options)`

Desenha incertezas em observações numéricas alinhadas com `Axes.errorbar`. Os erros opcionais devem ser não negativos. Use escalar, vetor de N elementos, matriz `(2, N)` com desvios inferiores e superiores ou nome de coluna para um vetor. Os erros representam deslocamentos na unidade original dos dados.

```python
fig, ax = charts.errorbar(x=x, y=y, yerr=0.5)
fig, ax = charts.errorbar(x=x, y=y, yerr=[[0.1]*5, [0.3]*5],
                          fmt="o", capsize=4, ecolor="teal")
```

### regression

`regression(data=None, *, x, y, fitted, fitted_x=None, observed_label="Observações", fitted_label="Modelo", scatter_options=None, **options)`

Apresenta as observações X e Y com `Axes.scatter` e a previsão fornecida em `fitted` com `Axes.plot`, com legenda por padrão. `fitted_x` é opcional e usa X quando omitido. A previsão e suas coordenadas aceitam séries diretas ou nomes no DataFrame. Ordene `fitted_x` na ordem em que deseja conectar os valores. Use `scatter_options` para os pontos observados e `**options` para a curva.

```python
fig, ax = charts.regression(frame, x="tempo", y="medida", fitted="referencia")
fig, ax = charts.regression(frame, x="tempo", y="medida",
                             fitted_x=[0, 2, 4], fitted=[1, 3, 5],
                             scatter_options={"color": "teal", "s": 36},
                             fitted_label="Curva fornecida", linestyle="--")
```

### residuals

`residuals(data=None, *, x, residuals, zero_line=True, **options)`

Desenha resíduos informados com `Axes.scatter` e inclui uma linha em zero quando `zero_line=True`. X e resíduos devem estar alinhados. Use os resíduos já calculados e informe no eixo qual convenção de sinal adotou.

```python
fig, ax = charts.residuals(x=x, residuals=[1, 1, -1, 1, 1])
fig, ax = charts.residuals(x=x, residuals=[1, 1, -1, 1, 1],
                           marker="s", ylim=(-2, 2), ylabel="Observado menos referência")
```

### area

`area(data=None, *, x, y, baseline=0, **options)`

Preenche a região entre Y e a referência usando `Axes.fill_between`. Informe X e Y alinhados. `baseline` aceita escalar, série alinhada ou uma coluna. As curvas podem ter lacunas. A figura representa a região visualmente, e seu retorno é a figura e o eixo.

```python
fig, ax = charts.area(x=x, y=y)
fig, ax = charts.area(frame, x="tempo", y="medida",
                      baseline="referencia", color="teal", alpha=0.35)
```

### stacked_bar

`stacked_bar(data=None, *, x, y, labels=None, horizontal=False, **options)`

Empilha séries Y nas posições X pelo `Axes.bar` ou `Axes.barh`. Informe componentes alinhados como colunas ou séries, com rótulos opcionais em `labels`. As bases dos valores positivos e negativos são acumuladas separadamente. Cada posição X deve representar uma única categoria ou observação.

```python
fig, ax = charts.stacked_bar(x=["A", "B"], y=[[2, 3], [4, 1]])
fig, ax = charts.stacked_bar(x=["A", "B"], y=[[2, -3], [4, -1]], horizontal=True,
                             labels=["Local", "Externo"], legend=True, alpha=0.75)
```

### stacked_area

`stacked_area(data=None, *, x, y, labels=None, **options)`

Empilha componentes alinhados com `Axes.stackplot`. Forneça séries em Y na ordem de empilhamento. A opção nativa `baseline` muda a posição das camadas, com `"zero"` para uma referência em zero. Use componentes não negativos se a leitura for de partes de um total positivo.

```python
fig, ax = charts.stacked_area(x=x, y=[y, np.ones_like(y)])
fig, ax = charts.stacked_area(frame, x="tempo", y=["medida", "referencia"],
                              labels=["A", "B"], legend=True, alpha=0.7)
```

### pie

`pie(data=None, *, labels, values, **options)`

Desenha proporções com `Axes.pie`. Informe rótulos e valores alinhados, finitos e não negativos, com ao menos um valor positivo. `legend=True` põe os rótulos na legenda. Com a normalização padrão do Matplotlib, as fatias representam frações da soma.

```python
fig, ax = charts.pie(labels=["A", "B", "C"], values=[4, 2, 5])
fig, ax = charts.pie(labels=["A", "B", "C"], values=[4, 2, 5], legend=True,
                     autopct="%1.0f%%", startangle=90, title="Composição")
```

## Gráficos estatísticos

### histogram

`histogram(data=None, *, x, bins="auto", stat=None, **options)`

Agrupa a amostra univariada e finita X com `Axes.hist`. `bins` aceita número de classes, regra do NumPy ou bordas. `stat` aceita `"count"`, `"density"`, `"frequency"` (contagem por largura), `"probability"`, `"proportion"` e `"percent"`. As três últimas usam o total nas classes exibidas. Use bordas ou quantidade de classes explícitas para pesos, e confira se o intervalo cobre os dados desejados.

```python
fig, ax = charts.histogram(x=sample)
fig, ax = charts.histogram(x=sample, bins=[1, 2, 3, 4, 5], stat="percent",
                           edgecolor="white", color="teal", ylabel="Percentual por classe")
```

### density

`density(data=None, *, x, domain=None, points=256, bw_method=None, weights=None, **options)`

Estima densidade KDE gaussiana univariada do SciPy e desenha o resultado com `Axes.plot`. X exige pelo menos dois valores distintos. `weights` aceita coluna ou série com pesos não negativos e pelo menos dois pontos distintos de peso positivo. `domain=(mín, máx)` e `points` controlam a grade e o domínio padrão vai do mínimo ao máximo observado. As caudas podem continuar fora do intervalo exibido. `bw_method` controla a suavização.

```python
fig, ax = charts.density(x=sample)
fig, ax = charts.density(x=sample, domain=(-1, 7), points=300,
                         bw_method="silverman", color="teal", ylabel="Densidade estimada")
```

### ecdf

`ecdf(data=None, *, x, weights=None, **options)`

Desenha a distribuição acumulada empírica com `Axes.ecdf`, em ordem crescente de X. Pesos opcionais podem ser coluna ou série e precisam ser não negativos, com soma positiva. Use `complementary` para a acumulada complementar e `compress=True` para representar empates pelo peso total correspondente.

```python
fig, ax = charts.ecdf(x=sample)
fig, ax = charts.ecdf(x=sample, complementary=True, compress=True, color="teal")
```

### boxplot

`boxplot(data=None, *, y, x=None, labels=None, **options)`

Compara quartis, mediana e dispersão com `Axes.boxplot`. Use uma amostra, amostras independentes de tamanhos possivelmente distintos, ou uma série Y e categorias X alinhadas. `labels` substitui os rótulos dos grupos. As hastes padrão seguem 1,5 intervalo interquartil até as observações elegíveis. Use `whis` para outra convenção.

```python
fig, ax = charts.boxplot(y=sample)
fig, ax = charts.boxplot(groups, x="grupo", y="medida",
                         orientation="horizontal", patch_artist=True, showmeans=True)
```

### violin

`violin(data=None, *, y, x=None, labels=None, **options)`

Compara a forma das distribuições por estimativa de densidade com `Axes.violinplot`. Aceita os mesmos agrupamentos de `boxplot`. `bw_method`, `points`, `orientation` e `showmedians` controlam o desenho. A largura visual é relativa à densidade de cada grupo e não expressa sua contagem.

```python
fig, ax = charts.violin(y=sample)
fig, ax = charts.violin(y=[sample, [2, 2.5, 3, 5, 8]], labels=["A", "B"],
                        showmedians=True, bw_method=0.4)
```

### hexbin

`hexbin(data=None, *, x, y, **options)`

Conta coordenadas numéricas por célula hexagonal com `Axes.hexbin`. Ajuste `gridsize` para controlar a malha. Se fornecer `C` alinhado e `reduce_C_function`, cada célula representa essa redução (a média é o padrão com C). Aceita escalas de eixos `"linear"` e `"log"`, e a escala log exige observações positivas. Opções como `mincnt` e `extent` delimitam explicitamente a apresentação.

```python
fig, ax = charts.hexbin(x=x, y=y, gridsize=5)
fig, ax = charts.hexbin(x=np.tile(x, 8), y=np.tile(y, 8), gridsize=8,
                        mincnt=1, colorbar=True, colorbar_options={"label": "Contagem"}, cmap="magma")
```

## Gráficos matemáticos

### function

`function(func, *, domain=None, intervals=None, points=400, labels=None, vectorized=True, **options)`

Avalia um callable Python ou uma sequência de callables e desenha com `Axes.plot`. Forneça um par crescente e finito em `domain` (padrão `(-1, 1)`) ou pares ordenados sem sobreposição em `intervals`. `points` é a quantidade inteira de amostras por intervalo, com os dois extremos incluídos. `labels` identifica cada função e ativa a legenda por padrão. Um callable vetorizado recebe o array NumPy inteiro e pode retornar um escalar ou um array de forma compatível. Use `vectorized=False` para funções escalares, como as do módulo `math`.

Um resultado `None`, mascarado, `NaN` ou infinito cria uma lacuna. Exceções da função são propagadas. Se a descontinuidade está entre amostras finitas, forneça intervalos distintos que terminem e recomecem em cada lado do ponto problemático. Cada intervalo é um artista separado com a mesma cor da função. A malha finita pode perder oscilações ou outras variações entre amostras.

```python
fig, ax = charts.function(lambda t: 2 * t + 1, domain=(-2, 2))
fig, ax = charts.function([lambda t: t + 1, lambda t: t**2], domain=(-2, 2),
                          labels=["Afim", "Quadrática"], origin=True, points=201)
fig, ax = charts.function([np.exp, np.log], domain=(0.1, 2), labels=["Exponencial", "Logarítmica"])
fig, ax = charts.function([np.sin, np.cos], domain=(-np.pi, np.pi), labels=["Seno", "Cosseno"])
fig, ax = charts.function(lambda t: 1 / t, intervals=[(-2, -0.1), (0.1, 2)],
                          points=200, ylim=(-10, 10), vlines=[0])
```

### parametric

`parametric(x_func, y_func, *, domain, points=400, vectorized=True, **options)`

Avalia os dois callables em um parâmetro com domínio crescente e finito e desenha a curva com `Axes.plot`. `points` e `vectorized` seguem `function`. Cada coordenada precisa de forma compatível com o parâmetro. Resultados indefinidos interrompem a curva no ponto correspondente.

```python
fig, ax = charts.parametric(np.cos, np.sin, domain=(0, 2 * np.pi))
fig, ax = charts.parametric(lambda t: 2 * np.cos(t), np.sin, domain=(0, 2 * np.pi),
                            aspect="equal", points=300, color="teal")
```

### polar

`polar(theta, r, **options)`

Usa `PolarAxes.plot` com ângulos `theta` em radianos e raios `r` alinhados. O raio aceita lacunas. As conexões seguem a ordem informada. Para fechar uma curva, inclua o ponto final correspondente.

```python
theta = np.linspace(0, 2 * np.pi, 160)
fig, ax = charts.polar(theta, np.ones_like(theta))
fig, ax = charts.polar(theta, 1 + 0.3 * np.cos(3 * theta),
                       ylim=(0, 1.4), color="teal", title="Raio periódico")
```

### step

`step(data=None, *, x, y, where="pre", **options)`

Desenha Y em degraus com `Axes.step` nas posições X fornecidas. Y aceita lacunas. `where` escolhe a transição `"pre"`, `"post"` ou `"mid"`. Forneça X ordenado quando quiser que os degraus expressem intervalos crescentes.

```python
fig, ax = charts.step(x=x, y=y)
fig, ax = charts.step(x=x, y=y, where="post", marker="o", color="teal")
```

### stem

`stem(data=None, *, x, y, **options)`

Desenha uma haste por par numérico X e Y pelo `Axes.stem`. Personalize `bottom`, `linefmt`, `markerfmt` e `basefmt`. Cada haste começa na base compartilhada.

```python
fig, ax = charts.stem(x=x, y=y)
fig, ax = charts.stem(x=x, y=y, bottom=1, linefmt="C2-", markerfmt="C2o", basefmt="k:")
```

### fill_between

`fill_between(data=None, *, x, y1, y2=0, **options)`

Preenche a faixa entre curvas alinhadas com `Axes.fill_between`. `y1` é uma série. `y2` pode ser escalar, série ou coluna. Ambas aceitam lacunas. Uma máscara booleana `where` define as regiões de interesse. Um intervalo é preenchido quando as duas extremidades atendem à máscara. Para curvas que se cruzam, `interpolate=True` permite ao artista encerrar o preenchimento no cruzamento estimado entre as amostras.

```python
fig, ax = charts.fill_between(x=x, y1=y, y2=y - 1)
fig, ax = charts.fill_between(x=x, y1=y, y2=3, where=y > 3,
                              interpolate=True, color="teal", alpha=0.4)
```

## Gráficos científicos em 2D

Em contornos e superfícies, forneça vetores X e Y e uma matriz `(len(y), len(x))`, ou duas grades bidimensionais compatíveis com a matriz. Matrizes podem ser arrays NumPy, sequências aninhadas ou DataFrames numéricos já organizados como grade.

### heatmap

`heatmap(data, *, annot=False, fmt=".2g", annot_kws=None, mask=None, cbar=None, image_origin=None, **options)`

Mostra uma matriz com `Axes.imshow`. Usa nomes de colunas dos DataFrames e o índice de linhas do Pandas. `annot` escreve valores visíveis no formato `fmt` com opções de texto em `annot_kws`. `mask` aceita matriz booleana do mesmo tamanho e oculta as células marcadas. `colorbar` vale `True` por padrão e `cbar` é um alias. `image_origin` aceita `"upper"` ou `"lower"` e define onde aparece a primeira linha. Use `extent` para informar os limites externos das células. Os rótulos e as anotações ficam nos centros das células.

```python
fig, ax = charts.heatmap([[1, 2], [3, 4]])
matrix = pd.DataFrame({"Leste": [2, np.nan], "Oeste": [5, 8]}, index=["Norte", "Sul"])
fig, ax = charts.heatmap(matrix, annot=True, fmt=".0f", cmap="viridis",
                         interpolation="nearest", colorbar_options={"label": "Medida"})
```

### quiver

`quiver(x, y, u, v, *, c=None, **options)`

Desenha vetores com `Axes.quiver`. Use quatro séries unidimensionais alinhadas para pontos esparsos, ou matrizes U e V na mesma grade X/Y. `c` é uma série ou matriz numérica com a forma do campo. A escala e o ângulo das setas seguem as opções nativas. Use `angles="xy"`, `scale_units="xy"` e `scale=1` para ler as componentes nas unidades dos eixos cartesianos.

```python
fig, ax = charts.quiver([0, 1], [0, 1], [1, 0], [0, 1])
fig, ax = charts.quiver(xx[::3, ::3], yy[::3, ::3], -yy[::3, ::3], xx[::3, ::3],
                        c=zz[::3, ::3], cmap="plasma", colorbar=True,
                        angles="xy", scale_units="xy", scale=3)
```

### contour

`contour(x, y, z, **options)`

Desenha os níveis de Z em grade com `Axes.contour`. Passe níveis ordenados em `levels` ou uma quantidade para que o Matplotlib os selecione. Lacunas podem interromper curvas. As posições das isolinhas são aproximadas a partir da grade.

```python
fig, ax = charts.contour(gx, gy, zz)
fig, ax = charts.contour(xx, yy, zz, levels=[0.5, 1, 2, 4], cmap="cividis",
                         linewidths=2, aspect="equal")
```

### contourf

`contourf(x, y, z, **options)`

Preenche faixas de Z com `Axes.contourf`. A grade segue `contour`. Os limites em `levels` definem faixas de cor. Use `extend` para representar valores abaixo ou acima dos níveis fornecidos.

```python
fig, ax = charts.contourf(gx, gy, zz)
fig, ax = charts.contourf(gx, gy, zz, levels=[0, 0.5, 1, 2, 4],
                          cmap="plasma", extend="max", colorbar=True)
```

### streamplot

`streamplot(x, y, u, v, **options)`

Traça linhas de fluxo com `Axes.streamplot`. Use vetores X/Y crescentes com espaçamento uniforme ou grades retangulares equivalentes, e matrizes U/V da mesma forma. Lacunas de componentes podem interromper as linhas. `density`, `start_points`, `linewidth` e `color` controlam a integração visual nativa. Para barra de cores, forneça em `color` a matriz de escala na mesma grade. As linhas descrevem o campo informado no instante ou condição representada.

```python
fig, ax = charts.streamplot(gx, gy, -yy, xx)
fig, ax = charts.streamplot(gx, gy, -yy, xx, color=np.hypot(xx, yy), cmap="viridis",
                            colorbar=True, density=0.7, arrowsize=1.2)
```

## Gráficos tridimensionais

Use eixos existentes criados com `projection="3d"` ou deixe o construtor criá-los. Todos os métodos retornam a figura raiz e um `Axes3D`. A câmera é expressa por `elev`, `azim`, `roll` e `proj_type`. A escala e os limites usam a unidade original de cada coordenada. O Matplotlib 3.11 projeta eixos com escalas não lineares. Use `box_aspect` para controlar a proporção visual da caixa. Em cenas com objetos sobrepostos, a projeção em 2D e a ordem de profundidade podem dificultar a leitura. [API de Axes3D](https://matplotlib.org/stable/api/toolkits/mplot3d/axes3d.html)

### scatter3d

`scatter3d(data=None, *, x, y, z, **options)`

Desenha três séries numéricas alinhadas com `Axes3D.scatter`. `s` controla o tamanho, `alpha` a transparência e `c` pode fornecer uma grandeza escalar por observação. Use `depthshade=False` para desativar o sombreamento por profundidade e comparar cores pela escala.

```python
fig, ax = charts.scatter3d(x=x, y=y, z=x**2)
fig, ax = charts.scatter3d(x=x, y=y, z=x**2, c=y, s=45, alpha=0.75,
                           cmap="plasma", colorbar=True, depthshade=False, zlabel="Altura")
```

### line3d

`line3d(data=None, *, x, y, z, **options)`

Conecta três séries numéricas alinhadas com `Axes3D.plot`. As conexões seguem a ordem fornecida e cada coordenada aceita lacunas. Informe todas as coordenadas de ao menos um ponto.

```python
fig, ax = charts.line3d(x=x, y=y, z=x**2)
fig, ax = charts.line3d(x=x + 1, y=y, z=x**2, xscale="log",
                        color="teal", marker="o", label="Trajeto", legend=True)
```

### surface

`surface(x, y, z, **options)`

Desenha uma matriz em grade com `Axes3D.plot_surface`. Z é a altura já calculada e aceita lacunas. A chamada usa a grade inteira por padrão. Para reduzir o desenho, use `rcount` e `ccount` como máximos de amostras, ou use os passos `rstride` e `cstride` do Matplotlib. Forneça mapa de cores para interpretar a altura pela cor. Com `colorbar=True` e sem cores explícitas por face, o método usa o mapa do estilo ou o mapa padrão.

```python
fig, ax = charts.surface(gx, gy, zz)
fig, ax = charts.surface(xx, yy, zz, cmap="viridis", colorbar=True, alpha=0.85,
                         rcount=12, ccount=14, elev=35, azim=20, proj_type="ortho")
```

### wireframe

`wireframe(x, y, z, **options)`

Desenha a malha de uma matriz Z com `Axes3D.plot_wireframe`. Usa a grade inteira por padrão. Use `rcount` e `ccount` ou `rstride` e `cstride` para selecionar menos linhas. Z aceita lacunas. Este artista representa linhas de malha com cor de traço.

```python
fig, ax = charts.wireframe(gx, gy, zz)
fig, ax = charts.wireframe(gx, gy, zz, rstride=3, cstride=3,
                           color="teal", linewidth=0.8, box_aspect=(2, 1, 1))
```

### contour3d

`contour3d(x, y, z, **options)`

Desenha isolinhas no espaço com `Axes3D.contour`. Use a grade e os níveis como em `contour`. `zdir` e `offset` permitem projetar as linhas num plano escolhido. A resolução da grade limita o detalhe das curvas.

```python
fig, ax = charts.contour3d(gx, gy, zz)
fig, ax = charts.contour3d(gx, gy, zz, levels=[0.5, 1, 2, 4],
                           cmap="viridis", zdir="z", offset=-1, zlim=(-1, 5))
```

### contourf3d

`contourf3d(x, y, z, **options)`

Desenha faixas preenchidas a partir de Z com `Axes3D.contourf`. Use níveis crescentes para delimitar as faixas. `zdir` e `offset` permitem exibi-las num plano de referência.

```python
fig, ax = charts.contourf3d(gx, gy, zz)
fig, ax = charts.contourf3d(gx, gy, zz, levels=[0, 1, 2, 5],
                            zdir="z", offset=0, alpha=0.9, cmap="plasma", colorbar=True)
```

### quiver3d

`quiver3d(x, y, z, u, v, w, *, c=None, **options)`

Desenha vetores com `Axes3D.quiver`. Coordenadas e componentes numéricas podem ser escalares, séries ou grades com formas compatíveis por broadcasting NumPy. `c` pode associar um escalar a cada seta. `length`, `normalize`, `pivot` e `arrow_length_ratio` controlam a geometria. Com `normalize=True`, a variação do comprimento original fica fora do desenho das setas e pode ser codificada pela cor.

```python
fig, ax = charts.quiver3d([0, 1], 0, 0, [1, 0], [0, 1], 1)
fig, ax = charts.quiver3d([0, 1], 0, 0, [2, 0], [0, 4], 1,
                          length=0.75, normalize=True, c=[2, 4], cmap="plasma", colorbar=True)
```

### bar3d

`bar3d(x, y, z, dx, dy, dz, *, c=None, **options)`

Desenha barras com `Axes3D.bar3d`. Informe coordenadas de ancoragem e dimensões por escalares, séries ou arrays compatíveis por broadcasting. `c` associa um escalar de cor a cada barra e desativa o sombreamento por padrão. Com muitos elementos, algumas barras podem ocultar outras conforme o ângulo de câmera.

```python
fig, ax = charts.bar3d([0, 1], 0, 0, 0.4, 0.5, [2, 3])
fig, ax = charts.bar3d([0, 1], [1, 0], 0, 0.4, 0.5, [2, 3],
                       c=[2, 3], colorbar=True, cmap="cividis", elev=45, azim=30)
```

### trisurf

`trisurf(data=None, *, x, y, z, **options)`

Desenha a superfície que liga pontos irregulares com `Axes3D.plot_trisurf`. Forneça ao menos três pontos numéricos alinhados que permitam triangulação no plano XY. Para informar a conectividade, use `triangles` com índices dos vértices. A triangulação é uma aproximação visual e pode cruzar lacunas, fronteiras ou regiões que a geometria física deveria excluir.

```python
fig, ax = charts.trisurf(x=[0, 2, 0, 0.6], y=[0, 0, 2, 0.4], z=[1, 2, 3, 2])
fig, ax = charts.trisurf(x=[0, 2, 0, 0.6], y=[0, 0, 2, 0.4], z=[1, 2, 3, 2],
                         triangles=[[0, 1, 3], [1, 2, 3], [2, 0, 3]],
                         cmap="viridis", colorbar=True, edgecolor="0.4")
```

### function3d

`function3d(func, *, x_domain, y_domain, resolution=100, vectorized=True, **options)`

Avalia o callable `func(x, y)` na grade dos domínios finitos de X e Y e usa `surface`. `resolution` aceita uma dimensão inteira ou o par `(nx, ny)`, com pelo menos 2 pontos em cada direção. Pode retornar escalar ou array compatível com `(ny, nx)`. A avaliação usa as mesmas regras de `function` para resultados indefinidos. Separe as regiões conhecidas de descontinuidade em chamadas diferentes para controlar onde a superfície pode conectá-las.

```python
fig, ax = charts.function3d(func=lambda u, v: u**2 + v**2,
                            x_domain=(-5, 5), y_domain=(-5, 5), resolution=100)
fig, ax = charts.function3d(lambda u, v: np.sin(u) * np.cos(v),
                            x_domain=(-3, 3), y_domain=(-2, 2), resolution=(46, 34),
                            cmap="coolwarm", colorbar=True, roll=10, azim=135,
                            title="Superfície periódica", zlabel="z")
```

### parametric3d

`parametric3d(x_func, y_func, z_func, *, domain, points=400, vectorized=True, **options)`

Avalia os três callables no domínio do parâmetro e desenha com `Axes3D.plot`. Informe domínio crescente e finito. `points` e `vectorized` seguem `function`, assim como a representação dos pontos indefinidos.

```python
fig, ax = charts.parametric3d(np.cos, np.sin, lambda t: t, domain=(0, 4 * np.pi))
fig, ax = charts.parametric3d(np.cos, np.sin, lambda t: 0.1 * t, domain=(0, 6 * np.pi),
                              points=600, elev=20, azim=60, linewidth=2, color="teal")
```

## Composição de figuras

Use `plt.subplots`, `Figure.add_subplot` ou `GridSpec` para escolher o layout. Nos métodos, `ax=` coloca cada visualização na posição escolhida.

```python
fig = plt.figure(figsize=(10, 7), layout="constrained")
isolines = fig.add_subplot(221)
polar_axis = fig.add_subplot(222, projection="polar")
front = fig.add_subplot(223, projection="3d")
side = fig.add_subplot(224, projection="3d")

charts.contourf(gx, gy, zz, ax=isolines, title="Curvas de nível")
charts.polar(theta, 1 + 0.2 * np.cos(theta), ax=polar_axis, title="Raio")
charts.surface(gx, gy, zz, ax=front, elev=30, azim=30, title="Vista A")
charts.surface(gx, gy, zz, ax=side, elev=50, azim=120, title="Vista B")
```

```python
fig, (observed_axis, residual_axis) = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
charts.regression(frame, x="tempo", y="medida", fitted="referencia", ax=observed_axis)
charts.residuals(x=x, residuals=[1, 1, -1, 1, 1], ax=residual_axis, title="Resíduos")
```

## Personalização de Figure e Axes

Ajuste a figura e os eixos retornados com os métodos nativos. Use os artistas do eixo para alterar estilos após a construção.

```python
fig, ax = charts.function(lambda t: t**2, domain=(-2, 2), xlabel="t", ylabel="f(t)")
ax.spines["top"].set_visible(False)
ax.lines[0].set_linewidth(2.5)
ax.annotate("Vértice", xy=(0, 0), xytext=(0.4, 0.8), arrowprops={"arrowstyle": "->"})
fig.set_size_inches(6, 4)
```

## Interatividade

- Use `%matplotlib inline` no notebook ou na Python Interactive Window do VS Code para saída estática na célula. Exiba a figura deixando `fig` como última expressão ou chamando `display(fig)`.
- Para rotação, pan e zoom no notebook, avalie `ipympl` com kernel ativo. Instale no ambiente do projeto com `uv pip install --python .venv/bin/python ipympl` e use `%matplotlib widget` ou `%matplotlib ipympl` antes de criar as figuras. Trata-se de uma instalação local opcional. Compatibilidade e funcionamento dependem do frontend de widgets e do kernel. [ipympl](https://matplotlib.org/ipympl/) · [Tabela de compatibilidade](https://matplotlib.org/ipympl/installing.html)
- Em scripts e REPL com ambiente gráfico, um backend como `QtAgg` ou `TkAgg` permite janela externa com `plt.show()`. Em WSL2, isso requer uma sessão gráfica disponível e o toolkit instalado na distribuição. Os controles de rotação e zoom 3D dependem do backend. [Figuras interativas](https://matplotlib.org/stable/users/explain/figure/interactive.html)
- Para execução sem janela, escolha `MPLBACKEND=Agg` no comando do script ou nos testes e exporte com `fig.savefig`. O módulo usa o backend selecionado pelo ambiente. [Backends](https://matplotlib.org/stable/users/explain/figure/backends.html)

## Exportação

Exporte a figura explicitamente com `savefig`. DPI afeta o PNG e qualquer conteúdo rasterizado. SVG e PDF podem conservar textos e traços vetoriais conforme as configurações do Matplotlib.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

fig, ax = charts.function(np.sin, domain=(-np.pi, np.pi), title="Seno", xlabel="Radianos")
with TemporaryDirectory() as destination:
    fig.savefig(Path(destination) / "seno.png", dpi=180, bbox_inches="tight")
    fig.savefig(Path(destination) / "seno.svg", bbox_inches="tight")
plt.close(fig)
```

Troque o diretório temporário por uma pasta de estudo para guardar os arquivos.

## Desempenho e memória

- Selecione as colunas e o recorte na consulta ou no LazyFrame antes de materializar. Para investigações grandes, escolha amostragem explícita e reprodutível, agregação por intervalo ou uma grade resumida. Nos rótulos ou no texto, indique o tamanho e a regra do recorte.
- Matplotlib pode ficar lento com milhões de pontos individuais, mesmo quando a consulta foi rápida. Um histograma, uma agregação por célula ou um campo em grade pode comunicar a distribuição com menos artistas.
- Controle `points` por intervalo e `resolution=(nx, ny)` para funções. A avaliação de uma superfície envolve `nx × ny` posições e memória proporcional. Se já tem uma grade, pode controlar a densidade desenhada sem recalculá-la.
- Colunas numéricas já compatíveis podem compartilhar memória durante a preparação. Máscaras, conversão de decimais, agrupamentos e os próprios artistas podem criar arrays adicionais. Use dados cuja precisão seja adequada para coordenadas e medidas em ponto flutuante.
- Feche figuras acumuladas com `plt.close(fig)`, sobretudo em loops. O módulo fecha uma figura que criou se a construção falhar. Um eixo fornecido pelo chamador permanece acessível e pode conter artistas parcialmente adicionados quando um erro ocorre.
