"""Gráficos sobre dados preparados e funções fornecidas pelo estudante."""

from collections.abc import Mapping, Sequence
from itertools import cycle
from numbers import Integral

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.cm import ScalarMappable
from matplotlib.colors import is_color_like
from matplotlib.figure import Figure
from matplotlib.projections.polar import PolarAxes
from matplotlib.ticker import ScalarFormatter
from mpl_toolkits.mplot3d import Axes3D
import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde

from . import _inputs as inputs
from .styles import ChartStyle


class ChartBuilder:
    """Constrói gráficos e retorna a figura e o eixo para composição e edição."""

    def __init__(self, style: ChartStyle | None = None):
        self.style = style if style is not None else ChartStyle()

    def _draw(
        self, draw, *, _projection="rectilinear", _legend=False, _grid=True, _cmap=False,
        ax=None, style=None, title=None, xlabel=None, ylabel=None, zlabel=None,
        xlim=None, ylim=None, zlim=None, xscale=None, yscale=None, zscale=None,
        aspect=None, box_aspect=None, elev=None, azim=None, roll=None, proj_type=None,
        xformatter=None, yformatter=None, zformatter=None, scientific=None,
        origin=False, hlines=(), vlines=(), annotations=(), legend=None, legend_options=None,
        colorbar=False, colorbar_options=None, **options,
    ) -> tuple[Figure, Axes]:
        visual = self.style if style is None else style
        created = ax is None
        if not created:
            compatible = {
                "rectilinear": isinstance(ax, Axes) and ax.name == "rectilinear",
                "polar": isinstance(ax, PolarAxes),
                "3d": isinstance(ax, Axes3D),
            }
            if not compatible[_projection]:
                raise ValueError(f"O gráfico exige um eixo Matplotlib {_projection!r}.")
        if _projection != "3d" and any(value is not None for value in (
            zlabel, zlim, zscale, zformatter, box_aspect, elev, azim, roll, proj_type,
        )):
            raise ValueError("As opções de Z, câmera e box_aspect exigem um eixo 3D.")
        if _projection != "rectilinear" and (origin or len(hlines) or len(vlines)):
            raise ValueError("Origem e linhas de referência exigem um eixo cartesiano 2D.")
        if _projection == "polar" and xscale not in (None, "linear"):
            raise ValueError("O ângulo polar usa escala linear em radianos.")
        if scientific is not None and scientific not in ("x", "y", "z", "both"):
            raise ValueError("scientific deve ser 'x', 'y', 'z' ou 'both'.")
        if scientific == "z" and _projection != "3d":
            raise ValueError("A notação científica em Z exige um eixo 3D.")

        figure = ax.get_figure(root=True) if not created else None
        try:
            if created:
                figure = plt.figure(figsize=visual.figsize, dpi=visual.dpi, layout=visual.layout)
                ax = figure.add_subplot(projection=_projection)
            if created or style is not None:
                ax.set_prop_cycle(color=visual._colors())
            if _cmap and options.get("colors") is None:
                if visual.cmap is not None:
                    options.setdefault("cmap", visual.cmap)
                elif colorbar:
                    options.setdefault("cmap", plt.rcParams["image.cmap"])
            axes = ("x", "y", "z") if _projection == "3d" else ("x", "y")
            for axis, scale in zip(axes, (xscale, yscale, zscale)):
                if scale is not None:
                    set_scale = getattr(ax, f"set_{axis}scale")
                    if isinstance(scale, Mapping):
                        set_scale(**scale)
                    else:
                        set_scale(scale)
            legend = _legend if legend is None else legend
            artist = draw(ax, visual, legend, options)
            if title is not None:
                ax.set_title(title)
            for axis, label, limits, formatter in zip(
                axes, (xlabel, ylabel, zlabel), (xlim, ylim, zlim), (xformatter, yformatter, zformatter),
            ):
                if label is not None:
                    getattr(ax, f"set_{axis}label")(label)
                if limits is not None:
                    getattr(ax, f"set_{axis}lim")(*limits)
                axis_object = getattr(ax, f"{axis}axis")
                if scientific == axis or (scientific == "both" and axis in "xy"):
                    if formatter is not None or not isinstance(axis_object.get_major_formatter(), ScalarFormatter):
                        raise ValueError("Use scientific em eixos lineares sem formatador personalizado.")
                    ax.ticklabel_format(axis=axis, style="sci", scilimits=(0, 0))
                if formatter is not None:
                    axis_object.set_major_formatter(formatter)

            if aspect is not None:
                ax.set_aspect(aspect)
            if box_aspect is not None:
                ax.set_box_aspect(box_aspect)
            if proj_type is not None:
                ax.set_proj_type(proj_type)
            if any(angle is not None for angle in (elev, azim, roll)):
                ax.view_init(
                    elev=ax.elev if elev is None else elev,
                    azim=ax.azim if azim is None else azim,
                    roll=ax.roll if roll is None else roll,
                )
            if origin:
                if ax.get_xscale() == "log" or ax.get_yscale() == "log":
                    raise ValueError("A origem não é representável em escala logarítmica.")
                for side in ("left", "bottom"):
                    ax.spines[side].set_position("zero")
                for side in ("right", "top"):
                    ax.spines[side].set_visible(False)
            reference_color = "#ebedf2" if visual.theme == "dark" else "0.45"
            for value in hlines:
                ax.axhline(value, color=reference_color, linestyle="--", alpha=0.6)
            for value in vlines:
                ax.axvline(value, color=reference_color, linestyle="--", alpha=0.6)
            for annotation in annotations:
                ax.annotate(**annotation)
            if colorbar:
                if not isinstance(artist, ScalarMappable) or artist.get_array() is None:
                    raise ValueError("Este gráfico precisa de um artista com escala de cores para colorbar.")
                color_axis = figure.colorbar(artist, ax=ax, **(colorbar_options or {})).ax
                color_axis.tick_params(labelsize=visual.font_size)
                if visual.theme == "dark":
                    color_axis.tick_params(colors="#ebedf2")
                    color_axis.xaxis.label.set_color("#ebedf2")
                    color_axis.yaxis.label.set_color("#ebedf2")
            visual._apply(figure, ax, grid=_grid, created=created)
            if legend and ax.get_legend_handles_labels()[0]:
                legend_style = {}
                if visual.theme == "dark":
                    legend_style = {"facecolor": "#181b22", "labelcolor": "#ebedf2"}
                elif visual.theme == "light":
                    legend_style = {"facecolor": "#ffffff", "labelcolor": "#20242c"}
                ax.legend(**{"fontsize": visual.font_size, **legend_style, **(legend_options or {})})
        except BaseException:
            if created and figure is not None:
                plt.close(figure)
            raise
        return figure, ax

    def _native(self, method, *values, _projection="rectilinear", _cmap=False, **options):
        def draw(ax, style, legend, artist_options):
            return getattr(ax, method)(*values, **artist_options)

        return self._draw(draw, _projection=_projection, _cmap=_cmap, **options)

    def line(self, data=None, *, x, y, labels=None, **options) -> tuple[Figure, Axes]:
        """Desenha uma ou mais séries na ordem fornecida."""
        xs, ys, defaults = inputs.series(data, x, y, gaps=True)
        labels = inputs.named_labels(labels, defaults)

        def draw(ax, style, legend, artist_options):
            for values, label in zip(ys, labels):
                ax.plot(xs, values, **{"label": label, **artist_options})

        return self._draw(draw, **options)

    def bar(self, data=None, *, x, y, horizontal=False, **options) -> tuple[Figure, Axes]:
        """Desenha uma barra por par de categoria e valor."""
        xs, ys = inputs.coordinates(data, x, y, gaps=True)
        options.setdefault("label", y if isinstance(data, inputs.FRAMES) else getattr(y, "name", None))
        return self._native("barh" if horizontal else "bar", xs, ys, **options)

    def _scatter(self, coords, options, *, projection="rectilinear"):
        colors = options.get("c")
        count = len(coords[0])
        mapped = False
        if colors is not None and not isinstance(colors, str):
            values = np.asarray(colors)
            if values.dtype.kind in "biufc" or np.ma.isMaskedArray(colors):
                values = inputs.array(colors, "c", ndim=None)
                mapped = values.size == count and values.ndim <= 1
                options["c"] = values
        if options.get("s") is not None:
            sizes = inputs.array(options["s"], "s", ndim=None)
            if sizes.shape not in ((), (1,), (count,)) or (sizes < 0).any():
                raise ValueError("s deve ser não negativo, escalar ou ter um tamanho por ponto.")
            options["s"] = sizes
        return self._native("scatter", *coords, _projection=projection, _cmap=mapped, **options)

    def scatter(self, data=None, *, x, y, hue=None, palette=None, **options) -> tuple[Figure, Axes]:
        """Desenha observações com cor por grupo em hue ou valores contínuos em c."""
        xs, ys = inputs.coordinates(data, x, y)
        if hue is None:
            if palette is not None:
                raise ValueError("Informe hue para usar palette.")
            return self._scatter((xs, ys), options)
        groups = inputs.vector(data, hue, "hue", numeric=False)
        inputs.aligned(xs, ys, groups)
        levels = pd.unique(groups)

        def draw(ax, style, legend, artist_options):
            if any(key in artist_options for key in ("color", "c", "label", "cmap", "norm", "vmin", "vmax")):
                raise ValueError("Use palette para as cores dos grupos ou c para cores contínuas.")
            colors = style._colors()
            if palette is not None and not isinstance(palette, Mapping):
                colors = ChartStyle(palette=palette)._colors()
            for level, default_color in zip(levels, cycle(colors)):
                mask = groups == level
                group_options = dict(artist_options)
                for key in ("s", "alpha", "linewidths", "edgecolors", "facecolors"):
                    value = group_options.get(key)
                    if value is not None and not isinstance(value, str) and not np.isscalar(value):
                        if key in ("edgecolors", "facecolors") and is_color_like(value):
                            continue
                        values = np.asarray(value)
                        if len(values) == len(xs):
                            group_options[key] = values[mask]
                color = palette[level] if isinstance(palette, Mapping) else default_color
                ax.scatter(xs[mask], ys[mask], label=str(level), color=color, **group_options)

        if options.get("legend", True):
            legend_options = {"title": hue} if isinstance(data, inputs.FRAMES) else {}
            options["legend_options"] = {**legend_options, **(options.get("legend_options") or {})}
        return self._draw(draw, _legend=True, **options)

    def histogram(self, data=None, *, x, bins="auto", stat=None, **options) -> tuple[Figure, Axes]:
        """Distribui valores finitos em classes de frequência."""
        values = inputs.vector(data, x, "x")
        options.setdefault("label", x if isinstance(data, inputs.FRAMES) else getattr(x, "name", None))

        def draw(ax, style, legend, artist_options):
            weights = artist_options.pop("weights", None)
            if weights is not None:
                weights = inputs.array(weights, "weights")
                inputs.aligned(values, weights)
            if stat is None:
                ax.hist(values, bins=bins, weights=weights, **artist_options)
                return
            if "density" in artist_options:
                raise ValueError("Escolha stat ou density para o histograma.")
            if stat in ("count", "density"):
                ax.hist(values, bins=bins, weights=weights, density=stat == "density", **artist_options)
                return
            if stat not in ("frequency", "probability", "proportion", "percent"):
                raise ValueError(f"Estatística de histograma desconhecida: {stat!r}.")
            limits = artist_options.pop("range", None)
            heights, edges = np.histogram(values, bins=bins, range=limits, weights=weights)
            heights = heights.astype(float, copy=False)
            if stat == "frequency":
                heights /= np.diff(edges)
            else:
                total = heights.sum()
                if total == 0:
                    raise ValueError("A normalização exige peso total diferente de zero.")
                heights *= (100 if stat == "percent" else 1) / total
            ax.hist(edges[:-1], bins=edges, weights=heights, **artist_options)

        return self._draw(draw, **options)

    @staticmethod
    def _distributions(data, x, y, labels):
        if x is not None:
            categories, values = inputs.coordinates(data, x, y)
            groups = pd.unique(categories)
            samples = [values[categories == group] for group in groups]
            defaults = [str(group) for group in groups]
        elif isinstance(data, inputs.FRAMES):
            keys = (y,) if isinstance(y, str) else y
            if not isinstance(keys, Sequence) or not keys:
                raise ValueError("Informe uma ou mais colunas em y.")
            samples = [inputs.vector(data, key, "y") for key in keys]
            defaults = list(keys)
        else:
            if data is not None:
                raise TypeError("Informe um DataFrame materializado ou passe as amostras em y.")
            sources = inputs.multiple_series(y)
            samples = [inputs.array(sample, "y") for sample in sources]
            defaults = [getattr(sample, "name", None) for sample in sources]
        return samples, inputs.named_labels(labels, defaults)

    def boxplot(self, data=None, *, y, x=None, labels=None, **options) -> tuple[Figure, Axes]:
        """Compara quartis e dispersão de uma ou mais amostras."""
        samples, labels = self._distributions(data, x, y, labels)
        if any(label is not None for label in labels):
            options.setdefault("tick_labels", labels)
        return self._native("boxplot", samples, **options)

    def violin(self, data=None, *, y, x=None, labels=None, **options) -> tuple[Figure, Axes]:
        """Compara distribuições por densidade e medidas de posição."""
        samples, labels = self._distributions(data, x, y, labels)

        def draw(ax, style, legend, artist_options):
            ax.violinplot(samples, **artist_options)
            if any(label is not None for label in labels):
                positions = artist_options.get("positions", range(1, len(samples) + 1))
                vertical = artist_options.get("orientation", "vertical") == "vertical"
                set_ticks = ax.set_xticks if vertical else ax.set_yticks
                set_ticks(positions, labels)

        return self._draw(draw, **options)

    def heatmap(
        self, data, *, annot=False, fmt=".2g", annot_kws=None, mask=None, cbar=None,
        image_origin=None, **options,
    ) -> tuple[Figure, Axes]:
        """Exibe uma matriz pronta e marca células ausentes como lacunas."""
        values = inputs.matrix(data, "matriz")
        if mask is not None:
            mask = inputs.array(mask, "mask", ndim=2)
            if mask.dtype.kind != "b" or mask.shape != values.shape:
                raise ValueError("mask deve ser uma matriz booleana com a forma dos dados.")
            values = np.ma.array(values, mask=mask | np.isnan(values))
        else:
            values = np.ma.masked_invalid(values, copy=False)
        if not values.count():
            raise ValueError("O mapa deve conter pelo menos uma célula visível.")
        if cbar is not None:
            options.setdefault("colorbar", cbar)
        options.setdefault("colorbar", True)

        def draw(ax, style, legend, artist_options):
            artist_options.setdefault("aspect", "auto")
            artist = ax.imshow(values, origin=image_origin, **artist_options)
            left, right, bottom, top = artist.get_extent()
            rows, columns = values.shape
            xs = left + (np.arange(columns) + 0.5) * (right - left) / columns
            if artist.origin == "upper":
                bottom, top = top, bottom
            ys = bottom + (np.arange(rows) + 0.5) * (top - bottom) / rows
            if isinstance(data, inputs.FRAMES):
                ax.set_xticks(xs, data.columns)
            if isinstance(data, pd.DataFrame):
                ax.set_yticks(ys, data.index)
            if annot:
                hidden = np.ma.getmaskarray(values)
                for (row, col), value in np.ndenumerate(values.data):
                    if not hidden[row, col]:
                        red, green, blue, _ = artist.cmap(artist.norm(value))
                        brightness = 0.2126 * red + 0.7152 * green + 0.0722 * blue
                        text_options = {
                            "ha": "center", "va": "center", "fontsize": style.font_size,
                            "color": "black" if brightness > 0.55 else "white",
                            **(annot_kws or {}),
                        }
                        ax.text(xs[col], ys[row], format(value, fmt), **text_options)
            return artist

        return self._draw(draw, _cmap=True, _grid=False, **options)

    def pie(self, data=None, *, labels, values, **options) -> tuple[Figure, Axes]:
        """Exibe proporções não negativas com pelo menos um valor positivo."""
        names = inputs.vector(data, labels, "labels", numeric=False)
        weights = inputs.vector(data, values, "values")
        inputs.aligned(names, weights)
        if (weights < 0).any() or not (weights > 0).any():
            raise ValueError("A pizza exige valores não negativos e pelo menos um valor positivo.")

        def draw(ax, style, legend, artist_options):
            artist_options.setdefault("colors", style._colors())
            textprops = artist_options.pop("textprops", None) or {}
            artist_options.setdefault("labeldistance", None if legend else 1.1)
            foreground = {"color": "#ebedf2"} if style.theme == "dark" else {}
            ax.pie(weights, labels=names, textprops={
                "fontsize": style.font_size, **foreground, **textprops,
            }, **artist_options)

        return self._draw(draw, _grid=False, **options)

    def density(
        self, data=None, *, x, domain=None, points=256, bw_method=None, weights=None, **options,
    ) -> tuple[Figure, Axes]:
        """Avalia a KDE gaussiana de uma amostra univariada."""
        values = inputs.vector(data, x, "x")
        if len(values) < 2 or values.min() == values.max():
            raise ValueError("A densidade exige pelo menos dois valores distintos.")
        if weights is not None:
            weights = inputs.vector(data, weights, "weights")
            inputs.aligned(values, weights)
            if (weights < 0).any() or np.count_nonzero(weights) < 2:
                raise ValueError("Informe pelo menos dois pesos positivos e nenhum negativo.")
            if np.ptp(values[weights > 0]) == 0:
                raise ValueError("A densidade exige dois valores distintos com peso positivo.")
        bounds = (values.min(), values.max()) if domain is None else inputs.domain(domain, "domain")
        grid = np.linspace(*bounds, inputs.samples(points, "points"))
        kde = gaussian_kde(values, bw_method=bw_method, weights=weights)
        return self._native("plot", grid, kde(grid), **options)

    def ecdf(self, data=None, *, x, weights=None, **options) -> tuple[Figure, Axes]:
        """Exibe a distribuição acumulada empírica da amostra."""
        values = inputs.vector(data, x, "x")
        if weights is not None:
            weights = inputs.vector(data, weights, "weights")
            inputs.aligned(values, weights)
            if (weights < 0).any() or not (weights > 0).any():
                raise ValueError("A ECDF ponderada exige pesos não negativos com soma positiva.")
        return self._native("ecdf", values, weights=weights, **options)

    def hexbin(self, data=None, *, x, y, **options) -> tuple[Figure, Axes]:
        """Agrupa pontos por célula hexagonal no plano."""
        xs, ys = inputs.coordinates(data, x, y, numeric=True)
        for key in ("xscale", "yscale"):
            if options.get(key) not in (None, "linear", "log"):
                raise ValueError("hexbin aceita escalas linear e log por nome.")
        if options.get("C") is not None:
            colors = inputs.vector(data, options["C"], "C") if isinstance(options["C"], str) else inputs.array(
                options["C"], "C",
            )
            inputs.aligned(xs, colors)
            options["C"] = colors

        def draw(ax, style, legend, artist_options):
            for key, values in (("xscale", xs), ("yscale", ys)):
                scale = getattr(ax, f"get_{key}")()
                if scale not in ("linear", "log"):
                    raise ValueError("hexbin exige eixos com escala linear ou log.")
                if scale == "log" and (values <= 0).any():
                    raise ValueError("A escala logarítmica exige pontos estritamente positivos.")
                artist_options[key] = scale
            return ax.hexbin(xs, ys, **artist_options)

        return self._draw(draw, _cmap=True, **options)

    def errorbar(self, data=None, *, x, y, xerr=None, yerr=None, **options) -> tuple[Figure, Axes]:
        """Desenha observações com incertezas simétricas ou assimétricas."""
        xs, ys = inputs.coordinates(data, x, y, numeric=True)
        errors = {}
        for key, value in (("xerr", xerr), ("yerr", yerr)):
            if value is not None:
                source = inputs.column(data, value, key) if isinstance(value, str) else value
                error = inputs.array(source, key, ndim=None)
                if error.shape not in ((), (len(xs),), (2, len(xs))) or (error < 0).any():
                    raise ValueError(f"{key} deve ser não negativo e escalar, (N,) ou (2, N).")
                errors[key] = error
        return self._native("errorbar", xs, ys, **errors, **options)

    def regression(
        self, data=None, *, x, y, fitted, fitted_x=None, observed_label="Observações",
        fitted_label="Modelo", scatter_options=None, **options,
    ) -> tuple[Figure, Axes]:
        """Compara observações com uma curva de previsão já calculada."""
        xs, ys = inputs.coordinates(data, x, y)
        if fitted_x is None:
            model_x = xs
        else:
            source = inputs.column(data, fitted_x, "fitted_x") if isinstance(fitted_x, str) else fitted_x
            model_x = inputs.array(source, "fitted_x", numeric=False)
        source = inputs.column(data, fitted, "fitted") if isinstance(fitted, str) else fitted
        model_y = inputs.array(source, "fitted")
        inputs.aligned(model_x, model_y)

        def draw(ax, style, legend, artist_options):
            ax.scatter(xs, ys, **{"label": observed_label, **(scatter_options or {})})
            ax.plot(model_x, model_y, **{"label": fitted_label, **artist_options})

        return self._draw(draw, _legend=True, **options)

    def residuals(self, data=None, *, x, residuals, zero_line=True, **options) -> tuple[Figure, Axes]:
        """Exibe resíduos já calculados em relação a um eixo de referência."""
        xs, ys = inputs.coordinates(data, x, residuals)
        if zero_line:
            options["hlines"] = (0, *options.get("hlines", ()))
        return self._scatter((xs, ys), options)

    def area(self, data=None, *, x, y, baseline=0, **options) -> tuple[Figure, Axes]:
        """Preenche a área entre uma curva e uma referência."""
        return self.fill_between(data, x=x, y1=y, y2=baseline, **options)

    def stacked_bar(
        self, data=None, *, x, y, labels=None, horizontal=False, **options,
    ) -> tuple[Figure, Axes]:
        """Empilha componentes por categoria, com bases separadas por sinal."""
        xs, components, defaults = inputs.series(data, x, y)
        labels = inputs.named_labels(labels, defaults)

        def draw(ax, style, legend, artist_options):
            method, base_key = (ax.barh, "left") if horizontal else (ax.bar, "bottom")
            if base_key in artist_options:
                raise ValueError(f"A base {base_key} é calculada a partir dos componentes.")
            positive = np.zeros(len(xs))
            negative = np.zeros(len(xs))
            for values, label in zip(components, labels):
                base = np.where(values >= 0, positive, negative)
                method(xs, values, **{"label": label, **artist_options, base_key: base})
                positive += np.maximum(values, 0)
                negative += np.minimum(values, 0)

        return self._draw(draw, **options)

    def stacked_area(self, data=None, *, x, y, labels=None, **options) -> tuple[Figure, Axes]:
        """Preenche as camadas formadas pelos componentes na ordem fornecida."""
        xs, components, defaults = inputs.series(data, x, y)
        labels = inputs.named_labels(labels, defaults)
        return self._native("stackplot", xs, *components, labels=labels, **options)

    def function(
        self, func, *, domain=None, intervals=None, points=400, labels=None,
        vectorized=True, **options,
    ) -> tuple[Figure, Axes]:
        """Avalia funções em intervalos explícitos e desenha cada trecho separadamente."""
        funcs = (func,) if callable(func) else func
        if not isinstance(funcs, Sequence) or not funcs or not all(map(callable, funcs)):
            raise TypeError("Informe uma função ou uma sequência de funções.")
        if intervals is None:
            intervals = [(-1, 1) if domain is None else domain]
        elif domain is not None:
            raise ValueError("Use domain ou intervals.")
        if not isinstance(intervals, (Sequence, np.ndarray)) or not len(intervals):
            raise ValueError("Informe pelo menos um intervalo de avaliação.")
        bounds = [inputs.domain(interval, "intervalo") for interval in intervals]
        if any(left[1] > right[0] for left, right in zip(bounds, bounds[1:])):
            raise ValueError("Os intervalos devem estar em ordem crescente e sem sobreposição.")
        count = inputs.samples(points, "points")
        domains = [np.linspace(*limits, count) for limits in bounds]
        for xs in domains:
            xs.flags.writeable = False
        labels = inputs.named_labels(labels, [None] * len(funcs))

        def draw(ax, style, legend, artist_options):
            for fn, label in zip(funcs, labels):
                line_options = {"label": label, **artist_options}
                has_finite = False
                for xs in domains:
                    ys = inputs.evaluate(fn, xs, vectorized=vectorized)
                    has_finite |= np.isfinite(ys).any()
                    line, = ax.plot(xs, ys, **line_options)
                    line_options.update(color=line.get_color(), label="_nolegend_")
                if not has_finite:
                    raise ValueError("Cada função deve ter pelo menos um resultado finito.")

        return self._draw(draw, _legend=any(label is not None for label in labels), **options)

    @staticmethod
    def _curve(funcs, domain, points, vectorized):
        parameter = np.linspace(*inputs.domain(domain, "domain"), inputs.samples(points, "points"))
        coords = [inputs.evaluate(func, parameter, vectorized=vectorized) for func in funcs]
        if not np.any(np.logical_and.reduce([np.isfinite(coord) for coord in coords])):
            raise ValueError("A curva exige pelo menos um ponto com todas as coordenadas finitas.")
        return coords

    def parametric(
        self, x_func, y_func, *, domain, points=400, vectorized=True, **options,
    ) -> tuple[Figure, Axes]:
        """Avalia as duas coordenadas de uma curva paramétrica."""
        coords = self._curve((x_func, y_func), domain, points, vectorized)
        return self._native("plot", *coords, **options)

    def polar(self, theta, r, **options) -> tuple[Figure, Axes]:
        """Desenha pares de ângulo em radianos e raio em um eixo polar."""
        angles = inputs.array(theta, "theta")
        radius = inputs.array(r, "r", gaps=True)
        return self._native("plot", *inputs.aligned(angles, radius), _projection="polar", **options)

    def quiver(self, x, y, u, v, *, c=None, **options) -> tuple[Figure, Axes]:
        """Desenha setas em pontos ou em uma grade bidimensional."""
        us = inputs.array(u, "u", ndim=None)
        vs = inputs.array(v, "v", ndim=None)
        if us.ndim != vs.ndim or us.shape != vs.shape or us.ndim not in (1, 2):
            raise ValueError("u e v devem ter a mesma forma, como vetores ou matrizes.")
        if us.ndim == 1:
            xs, ys, _ = inputs.aligned(inputs.array(x, "x"), inputs.array(y, "y"), us)
        else:
            xs, ys, _ = inputs.grid(x, y, us, z_name="u", gaps=False, min_size=1)
        values = (xs, ys, us, vs)
        if c is not None:
            colors = inputs.array(c, "c", ndim=us.ndim)
            if colors.shape != us.shape:
                raise ValueError("c deve ter a mesma forma das componentes do campo.")
            values = (*values, colors)
        return self._native("quiver", *values, _cmap=c is not None, **options)

    def contour(self, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha curvas de nível de uma matriz em grade."""
        return self._native("contour", *inputs.grid(x, y, z), _cmap=True, **options)

    def contourf(self, x, y, z, **options) -> tuple[Figure, Axes]:
        """Preenche as faixas delimitadas pelas curvas de nível."""
        return self._native("contourf", *inputs.grid(x, y, z), _cmap=True, **options)

    def step(self, data=None, *, x, y, where="pre", **options) -> tuple[Figure, Axes]:
        """Representa valores discretos por degraus."""
        return self._native("step", *inputs.coordinates(data, x, y, gaps=True), where=where, **options)

    def stem(self, data=None, *, x, y, **options) -> tuple[Figure, Axes]:
        """Representa sinais discretos com uma haste por ponto."""
        return self._native("stem", *inputs.coordinates(data, x, y, numeric=True), **options)

    def fill_between(self, data=None, *, x, y1, y2=0, **options) -> tuple[Figure, Axes]:
        """Preenche regiões entre duas curvas ou entre uma curva e um escalar."""
        xs, first = inputs.coordinates(data, x, y1, gaps=True)
        source = inputs.column(data, y2, "y2") if isinstance(y2, str) else y2
        second = inputs.array(source, "y2", ndim=None, gaps=True)
        if second.ndim:
            if second.ndim != 1:
                raise ValueError("y2 deve ser escalar ou uma série unidimensional.")
            inputs.aligned(xs, second)
        if options.get("where") is not None:
            mask = inputs.array(options["where"], "where")
            inputs.aligned(xs, mask)
            if mask.dtype.kind != "b":
                raise ValueError("where deve conter apenas valores booleanos.")
            options["where"] = mask
        return self._native("fill_between", xs, first, second, **options)

    def streamplot(self, x, y, u, v, **options) -> tuple[Figure, Axes]:
        """Traça linhas de fluxo para um campo em grade retangular regular."""
        xs, ys, us = inputs.grid(x, y, u, z_name="u")
        vs = inputs.matrix(v, "v")
        if vs.shape != us.shape:
            raise ValueError("u e v devem ter a mesma forma.")
        if not (np.isfinite(us) & np.isfinite(vs)).any():
            raise ValueError("O campo deve ter pelo menos um vetor com componentes finitas.")

        def draw(ax, style, legend, artist_options):
            return ax.streamplot(xs, ys, us, vs, **artist_options).lines

        color = options.get("color")
        return self._draw(draw, _cmap=color is not None and not is_color_like(color), **options)

    @staticmethod
    def _xyz(data, x, y, z, *, gaps=False):
        return inputs.aligned(*(
            inputs.vector(data, value, name, gaps=gaps)
            for name, value in (("x", x), ("y", y), ("z", z))
        ))

    def scatter3d(self, data=None, *, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha pontos no espaço usando três séries alinhadas."""
        return self._scatter(self._xyz(data, x, y, z), options, projection="3d")

    def line3d(self, data=None, *, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha uma trajetória ordenada no espaço."""
        coords = self._xyz(data, x, y, z, gaps=True)
        if not np.any(np.logical_and.reduce([np.isfinite(coord) for coord in coords])):
            raise ValueError("A curva exige pelo menos um ponto com todas as coordenadas finitas.")
        return self._native("plot", *coords, _projection="3d", **options)

    @staticmethod
    def _mesh_counts(values, options):
        if "rstride" not in options and "cstride" not in options:
            rows, columns = values.shape
            options.setdefault("rcount", rows)
            options.setdefault("ccount", columns)

    def surface(self, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha uma superfície a partir de uma matriz em grade."""
        grid = inputs.grid(x, y, z)
        self._mesh_counts(grid[2], options)
        has_facecolors = options.get("facecolors") is not None
        if has_facecolors and options.get("colorbar"):
            raise ValueError("Use o mapa da altura ou facecolors em uma superfície.")
        return self._native("plot_surface", *grid, _projection="3d", _cmap=not has_facecolors, **options)

    def wireframe(self, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha as linhas de uma malha 3D."""
        grid = inputs.grid(x, y, z)
        self._mesh_counts(grid[2], options)
        return self._native("plot_wireframe", *grid, _projection="3d", **options)

    def contour3d(self, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha as curvas de nível de uma grade no espaço."""
        return self._native("contour", *inputs.grid(x, y, z), _projection="3d", _cmap=True, **options)

    def contourf3d(self, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha faixas de nível preenchidas no espaço."""
        return self._native("contourf", *inputs.grid(x, y, z), _projection="3d", _cmap=True, **options)

    @staticmethod
    def _broadcast(**values):
        arrays = [inputs.array(value, name, ndim=None) for name, value in values.items()]
        try:
            return np.broadcast_arrays(*arrays)
        except ValueError as error:
            raise ValueError("As formas dos valores devem ser compatíveis por broadcasting.") from error

    def quiver3d(self, x, y, z, u, v, w, *, c=None, **options) -> tuple[Figure, Axes]:
        """Representa vetores espaciais e permite colorir cada seta por um escalar."""
        values = self._broadcast(x=x, y=y, z=z, u=u, v=v, w=w, **({} if c is None else {"c": c}))
        if c is None:
            return self._native("quiver", *values, _projection="3d", **options)
        return self._native(
            "quiver", *values[:-1], _projection="3d", _cmap=True,
            array=np.tile(values[-1].ravel(), 3), **options,
        )

    def bar3d(self, x, y, z, dx, dy, dz, *, c=None, **options) -> tuple[Figure, Axes]:
        """Desenha barras espaciais ancoradas em pontos com dimensões fornecidas."""
        values = self._broadcast(x=x, y=y, z=z, dx=dx, dy=dy, dz=dz, **({} if c is None else {"c": c}))
        if c is None:
            return self._native("bar3d", *(value.ravel() for value in values), _projection="3d", **options)
        options.setdefault("shade", False)
        return self._native(
            "bar3d", *(value.ravel() for value in values[:-1]), _projection="3d", _cmap=True,
            array=np.repeat(values[-1].ravel(), 6), **options,
        )

    def trisurf(self, data=None, *, x, y, z, **options) -> tuple[Figure, Axes]:
        """Desenha uma superfície triangulada de pontos irregulares."""
        xs, ys, zs = self._xyz(data, x, y, z)
        if len(xs) < 3:
            raise ValueError("A triangulação exige pelo menos três pontos.")
        return self._native("plot_trisurf", xs, ys, zs, _projection="3d", _cmap=True, **options)

    def function3d(
        self, func, *, x_domain, y_domain, resolution=100, vectorized=True, **options,
    ) -> tuple[Figure, Axes]:
        """Avalia z = f(x, y) em uma grade e representa a superfície."""
        if isinstance(resolution, Integral):
            resolution = (resolution, resolution)
        if not isinstance(resolution, Sequence) or len(resolution) != 2:
            raise ValueError("resolution deve ser um inteiro ou um par (nx, ny).")
        nx, ny = (inputs.samples(count, "resolution") for count in resolution)
        xs = np.linspace(*inputs.domain(x_domain, "x_domain"), nx)
        ys = np.linspace(*inputs.domain(y_domain, "y_domain"), ny)
        xx, yy = np.meshgrid(xs, ys, copy=False)
        xx.flags.writeable = False
        yy.flags.writeable = False
        zs = inputs.evaluate(func, xx, yy, vectorized=vectorized)
        return self.surface(xs, ys, zs, **options)

    def parametric3d(
        self, x_func, y_func, z_func, *, domain, points=400, vectorized=True, **options,
    ) -> tuple[Figure, Axes]:
        """Avalia as três coordenadas de uma trajetória paramétrica."""
        coords = self._curve((x_func, y_func, z_func), domain, points, vectorized)
        return self._native("plot", *coords, _projection="3d", **options)
