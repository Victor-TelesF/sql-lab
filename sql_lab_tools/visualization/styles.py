"""Padrões de aparência aplicados localmente a figuras e eixos."""

from dataclasses import dataclass
from typing import Literal

import matplotlib as mpl
import numpy as np
from matplotlib.typing import ColorType


@dataclass(frozen=True)
class ChartStyle:
    """Aparência reutilizável. Domínios, escalas e câmera pertencem ao gráfico."""

    figsize: tuple[float, float] = (10, 5)
    dpi: float = 100
    layout: Literal["constrained", "compressed", "tight", "none"] = "none"
    palette: str | tuple[ColorType, ...] = "tab10"
    cmap: str | mpl.colors.Colormap | None = None
    font_size: float = 10
    theme: Literal["default", "light", "dark"] = "default"
    grid: bool = True
    grid_minor: bool = False
    grid_axis: Literal["both", "x", "y"] = "both"
    grid_alpha: float = 0.3

    def __post_init__(self):
        if self.theme not in ("default", "light", "dark"):
            raise ValueError("theme deve ser 'default', 'light' ou 'dark'.")

    def _colors(self):
        if isinstance(self.palette, str):
            cmap = mpl.colormaps[self.palette]
            if isinstance(cmap, mpl.colors.ListedColormap) and cmap.N <= 20:
                return tuple(cmap.colors)
            return tuple(cmap(np.linspace(0, 1, 10)))
        if not self.palette:
            raise ValueError("A paleta deve conter pelo menos uma cor.")
        return tuple(mpl.colors.to_rgba(color) for color in self.palette)

    def _apply(self, figure, ax, *, grid=True, created=False):
        if self.theme != "default":
            background, foreground = (
                ("#181b22", "#ebedf2") if self.theme == "dark" else ("#ffffff", "#20242c")
            )
            if created:
                figure.set_facecolor(background)
            ax.set_facecolor(background)
            ax.tick_params(colors=foreground)
            ax.title.set_color(foreground)
            for spine in ax.spines.values():
                spine.set_edgecolor(foreground)
            for axis in (ax.xaxis, ax.yaxis, getattr(ax, "zaxis", None)):
                if axis is not None:
                    axis.label.set_color(foreground)
                if axis is not None and ax.name == "3d":
                    axis.set_pane_color(mpl.colors.to_rgba(background))
                    axis.line.set_color(foreground)

        ax.tick_params(labelsize=self.font_size)
        ax.title.set_fontsize(self.font_size + 2)
        for axis in (ax.xaxis, ax.yaxis, getattr(ax, "zaxis", None)):
            if axis is not None:
                axis.label.set_fontsize(self.font_size)

        if ax.name == "3d":
            ax.grid(grid and self.grid)
        else:
            ax.set_axisbelow(True)
            ax.grid(False, which="both")
            if grid and self.grid:
                ax.grid(True, which="major", axis=self.grid_axis, alpha=self.grid_alpha)
            if grid and self.grid_minor:
                ax.minorticks_on()
                ax.grid(True, which="minor", axis=self.grid_axis, alpha=self.grid_alpha)
