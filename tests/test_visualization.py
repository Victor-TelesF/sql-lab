import io
import math
import unittest
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
import numpy as np
import pandas as pd
import polars as pl

from sql_lab_tools.visualization import ChartBuilder, ChartStyle


class VisualizationTests(unittest.TestCase):
    def setUp(self):
        self.charts = ChartBuilder()
        self.figures_before = set(plt.get_fignums())
        self.addCleanup(self.close_new_figures)

    def close_new_figures(self):
        for number in set(plt.get_fignums()) - self.figures_before:
            plt.close(number)

    def test_eager_inputs_and_selected_columns(self):
        xs, ys = [0, 1, 2], [2, 4, 8]
        for frame_type in (pd.DataFrame, pl.DataFrame):
            with self.subTest(frame_type=frame_type):
                frame = frame_type({"x": xs, "y": ys, "ignored": ["a", "b", "c"]})
                with patch.object(frame_type, "to_numpy", side_effect=AssertionError("frame integral")):
                    fig, ax = self.charts.line(frame, x="x", y="y", legend=True)
                self.assertIsInstance(fig, Figure)
                self.assertIsInstance(ax, Axes)
                self.assertIs(ax.figure, fig)
                np.testing.assert_array_equal(ax.lines[0].get_ydata(), ys)
                self.assertEqual(ax.get_legend().get_texts()[0].get_text(), "y")

        for factory in (np.array, pd.Series, pl.Series, list, tuple, pd.Index):
            with self.subTest(factory=factory):
                _, ax = self.charts.scatter(x=factory(xs), y=factory(ys))
                np.testing.assert_array_equal(ax.collections[0].get_offsets(), np.column_stack((xs, ys)))

    def test_column_and_dimension_errors(self):
        duplicate = pd.DataFrame([[1, 2, 3]], columns=["x", "y", "y"])
        with self.assertRaisesRegex(ValueError, "única série"):
            self.charts.line(duplicate, x="x", y="y")
        with self.assertRaisesRegex(ValueError, "inexistente"):
            self.charts.line(pl.DataFrame({"x": [1]}), x="x", y="y")
        with self.assertRaisesRegex(TypeError, "materializado"):
            self.charts.line(pl.DataFrame({"x": [1], "y": [2]}).lazy(), x="x", y="y")
        with self.assertRaisesRegex(ValueError, "mesmo comprimento"):
            self.charts.scatter(x=[1, 2], y=[3])
        with self.assertRaisesRegex(ValueError, "dimensão"):
            self.charts.stem(x=[[1, 2]], y=[3, 4])
        with self.assertRaisesRegex(ValueError, "números reais"):
            self.charts.histogram(x=["1", "2"])
        with self.assertRaisesRegex(ValueError, "pelo menos um"):
            self.charts.line(x=[], y=[])
        self.assertEqual(set(plt.get_fignums()), self.figures_before)

    def test_missing_and_nonfinite_policies_preserve_input(self):
        pandas = pd.Series([2, pd.NA, 4], dtype="Int64")
        polars = pl.Series([2, None, 4])
        masked = np.ma.array([2, 9, 4], mask=[False, True, False])
        for values in (pandas, polars, masked, [2, None, 4]):
            with self.subTest(value_type=type(values)):
                _, ax = self.charts.line(x=range(3), y=values)
                np.testing.assert_array_equal(ax.lines[0].get_ydata(), [2, np.nan, 4])
                with self.assertRaisesRegex(ValueError, "finitos"):
                    self.charts.histogram(x=values)
        self.assertTrue(pd.isna(pandas.iloc[1]))
        self.assertEqual(polars.to_list(), [2, None, 4])
        np.testing.assert_array_equal(masked.data, [2, 9, 4])
        np.testing.assert_array_equal(masked.mask, [False, True, False])
        with self.assertRaisesRegex(ValueError, "finitos"):
            self.charts.line(x=[0, 1], y=[0, np.inf])
        with self.assertRaisesRegex(ValueError, "finitos"):
            self.charts.scatter(x=[0, 1], y=[0, np.nan])

    def test_series_order_datetime_and_labeled_overlays(self):
        timestamps = pd.date_range("2026-02-01", periods=3)[::-1]
        _, ax = self.charts.line(
            x=timestamps, y=[pd.Series([1, 4, 2]), pl.Series([2, 3, 5])],
            labels=["amostra", "referência"], legend=True,
        )
        self.assertEqual([line.get_label() for line in ax.lines], ["amostra", "referência"])
        np.testing.assert_array_equal(ax.lines[0].get_xdata(), timestamps.to_numpy())
        np.testing.assert_array_equal(ax.lines[1].get_ydata(), [2, 3, 5])

    def test_bar_and_signed_stacks(self):
        _, ax = self.charts.bar(x=["A", "B"], y=[2, -1], horizontal=True)
        self.assertEqual([bar.get_width() for bar in ax.patches], [2, -1])
        for horizontal in (False, True):
            _, ax = self.charts.stacked_bar(x=["A", "B"], y=[[1, -2], [-3, 4], [2, -1]],
                                           horizontal=horizontal)
            get_base = "get_x" if horizontal else "get_y"
            self.assertEqual([getattr(patch, get_base)() for patch in ax.patches], [0, 0, 0, 0, 1, -2])
        _, ax = self.charts.stacked_area(x=[0, 1], y=[[1, 2], [2, 1]], labels=["A", "B"], legend=True)
        self.assertEqual(len(ax.collections), 2)
        self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()], ["A", "B"])

    def test_grouped_scatter_and_colorbar(self):
        frame = pl.DataFrame({"x": [4, 1, 8], "y": [8, 2, 4], "group": ["B", "A", "B"]})
        _, ax = self.charts.scatter(frame, x="x", y="y", hue="group", s=[10, 20, 30],
                                    palette={"B": "red", "A": "blue"})
        np.testing.assert_array_equal(ax.collections[0].get_offsets(), [[4, 8], [8, 4]])
        np.testing.assert_array_equal(ax.collections[0].get_sizes(), [10, 30])
        legend = ax.get_legend()
        self.assertEqual(legend.get_title().get_text(), "group")
        self.assertEqual([text.get_text() for text in legend.get_texts()], ["B", "A"])
        fig, ax = self.charts.scatter(x=[4, 1], y=[8, 2], c=[10, 20], colorbar=True)
        self.assertEqual(len(fig.axes), 2)
        self.assertIs(fig.axes[1]._colorbar.mappable, ax.collections[0])

    def test_histogram_and_empirical_distribution(self):
        values = [0, 1, 1, 3]
        for stat, expected in ((None, [1, 3]), ("percent", [25, 75]),
                               ("frequency", [1, 1.5]), ("density", [0.25, 0.375])):
            with self.subTest(stat=stat):
                _, ax = self.charts.histogram(x=values, bins=[0, 1, 3], stat=stat)
                np.testing.assert_allclose([bar.get_height() for bar in ax.patches], expected)
        _, ax = self.charts.ecdf(x=[5, 2, 5], weights=[1, 3, 2])
        self.assertEqual(ax.lines[0].get_xdata()[-1], 5)
        self.assertEqual(ax.lines[0].get_ydata()[-1], 1)
        _, ax = self.charts.density(x=[0, 1, 2], domain=(-5, 7), points=801)
        self.assertAlmostEqual(np.trapezoid(ax.lines[0].get_ydata(), ax.lines[0].get_xdata()), 1, places=6)
        with self.assertRaisesRegex(ValueError, "distintos"):
            self.charts.density(x=[1, 1, 1])

    def test_box_and_violin_with_independent_groups(self):
        _, ax = self.charts.boxplot(y=[[-1, 0, 1], np.array([3, 4, 5, 8])], labels=["A", "B"])
        self.assertEqual([text.get_text() for text in ax.get_xticklabels()], ["A", "B"])
        frame = pl.DataFrame({"grupo": ["Z", "A", "Z", "A"], "valor": [1.1, 4, 2, 6]})
        _, ax = self.charts.violin(frame, x="grupo", y="valor", orientation="horizontal")
        self.assertEqual([text.get_text() for text in ax.get_yticklabels()], ["Z", "A"])
        self.assertEqual(len(ax.collections), 5)

    def test_heatmap_and_pie(self):
        frame = pd.DataFrame({"a": [np.nan, np.nan], "b": [2, 1]}, index=["R1", "R2"])
        before = frame.copy(deep=True)
        fig, ax = self.charts.heatmap(frame, annot=True, mask=[[False, False], [False, True]])
        pd.testing.assert_frame_equal(frame, before)
        self.assertEqual([text.get_text() for text in ax.get_xticklabels()], ["a", "b"])
        self.assertEqual([text.get_text() for text in ax.get_yticklabels()], ["R1", "R2"])
        self.assertEqual([text.get_text() for text in ax.texts], ["2"])
        self.assertEqual(np.ma.count_masked(ax.images[0].get_array()), 3)
        self.assertEqual(len(fig.axes), 2)
        _, ax = self.charts.heatmap(pd.DataFrame([[2, 4]]), annot=True, extent=(0, 4, 10, 12))
        self.assertEqual([text.get_position() for text in ax.texts], [(1, 11), (3, 11)])
        with self.assertRaisesRegex(ValueError, "finitos"):
            self.charts.heatmap(pl.DataFrame({"a": [1], "b": [np.inf]}))
        with self.assertRaisesRegex(ValueError, "números reais"):
            self.charts.heatmap(pl.DataFrame({"a": ["a"]}))
        _, ax = self.charts.pie(labels=["A", "B"], values=[1, 3], legend=True)
        np.testing.assert_allclose([wedge.theta2 - wedge.theta1 for wedge in ax.patches], [90, 270])
        self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()], ["A", "B"])
        with self.assertRaisesRegex(ValueError, "positivo"):
            self.charts.pie(labels=["A", "B"], values=[0, 0])

    def test_hexbin_and_errorbar(self):
        fig, ax = self.charts.hexbin(x=[1, 10, 10], y=[1, 2, 3], xscale="log", colorbar=True)
        self.assertEqual(ax.get_xscale(), "log")
        self.assertEqual(ax.collections[0].get_array().sum(), 3)
        self.assertEqual(len(fig.axes), 2)
        frame = pd.DataFrame({"x": [0, 1], "y": [2, 4], "std": [1, 0.5]})
        _, ax = self.charts.errorbar(frame, x="x", y="y", yerr="std", xerr=[[0.1, 0.2], [0.2, 0.3]])
        np.testing.assert_allclose(ax.collections[1].get_segments()[0], [[0, 1], [0, 3]])
        with self.assertRaisesRegex(ValueError, "não negativo"):
            self.charts.errorbar(x=[0], y=[1], yerr=[-1])

    def test_regression_and_residuals_use_supplied_values(self):
        frame = pd.DataFrame({"x": [0, 1], "y": [5, 10], "resid": [2, -2]})
        _, ax = self.charts.regression(frame, x="x", y="y", fitted=[1, 7, 12], fitted_x=[0, 0.5, 1],
                                       scatter_options={"marker": "s"}, linestyle="--")
        np.testing.assert_array_equal(ax.lines[0].get_ydata(), [1, 7, 12])
        self.assertEqual(ax.lines[0].get_linestyle(), "--")
        _, ax = self.charts.residuals(frame, x="x", residuals="resid")
        np.testing.assert_array_equal(ax.collections[0].get_offsets(), [[0, 2], [1, -2]])
        np.testing.assert_array_equal(ax.lines[0].get_ydata(), [0, 0])

    def test_function_discontinuities_and_scalar_evaluation(self):
        _, ax = self.charts.function(
            [lambda x: 1 / x, np.sin], intervals=[(-2, -1), (1, 2)], points=9, labels=["inversa", "seno"],
        )
        self.assertEqual(len(ax.lines), 4)
        self.assertEqual(ax.lines[0].get_color(), ax.lines[1].get_color())
        self.assertNotEqual(ax.lines[0].get_color(), ax.lines[2].get_color())
        self.assertLess(ax.lines[0].get_xdata()[-1], 0)
        self.assertGreater(ax.lines[1].get_xdata()[0], 0)
        self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()], ["inversa", "seno"])

        _, gaps = self.charts.function(lambda x: 1 / x, points=3)
        np.testing.assert_array_equal(gaps.lines[0].get_ydata(), [-1, np.nan, 1])
        _, scalar = self.charts.function(math.sin, domain=(0, math.pi / 2), points=3, vectorized=False)
        np.testing.assert_allclose(scalar.lines[0].get_ydata(), [0, np.sqrt(0.5), 1])
        _, constant = self.charts.function(lambda x: 4, points=5)
        np.testing.assert_array_equal(constant.lines[0].get_ydata(), [4] * 5)

    def test_bad_function_domains_shapes_and_undefined_values(self):
        for options in ({"domain": (1, 0)}, {"domain": (0, np.inf)}, {"points": 1}, {"points": True},
                        {"intervals": [(0, 2), (1, 3)]}, {"intervals": []},
                        {"domain": (0, 1), "intervals": [(0, 1)]}, {"labels": ["a", "b"]}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.charts.function(np.sin, **options)
        with self.assertRaisesRegex(ValueError, "compatível"):
            self.charts.function(lambda x: [1, 2], points=3)
        with self.assertRaisesRegex(ValueError, "resultado finito"):
            self.charts.function(lambda x: np.inf)
        with self.assertRaisesRegex(ValueError, "resolution"):
            self.charts.function3d(lambda x, y: x + y, x_domain=(0, 1), y_domain=(0, 1), resolution=(4, 1))
        self.assertEqual(set(plt.get_fignums()), self.figures_before)

    def test_parametric_polar_and_discrete_charts(self):
        _, ax = self.charts.parametric(np.cos, np.sin, domain=(0, 2 * np.pi), points=5)
        np.testing.assert_allclose(ax.lines[0].get_ydata(), [0, 1, 0, -1, 0], atol=1e-15)
        _, ax = self.charts.polar([0, np.pi / 2], [1, 2])
        self.assertEqual(ax.name, "polar")
        np.testing.assert_array_equal(ax.lines[0].get_xdata(), [0, np.pi / 2])
        _, ax = self.charts.step(x=[0, 1], y=[1, 2], where="post")
        self.assertEqual(ax.lines[0].get_drawstyle(), "steps-post")
        _, ax = self.charts.stem(x=[0, 1], y=[1, -1])
        self.assertEqual(len(ax.containers[0].stemlines.get_segments()), 2)
        _, ax = self.charts.area(x=[0, 1], y=[1, 2], baseline=-1)
        self.assertEqual(ax.collections[0].get_paths()[0].vertices[:, 1].min(), -1)
        _, ax = self.charts.fill_between(x=[0, 1, 2, 3], y1=[1, 2, 1, 2],
                                         y2=[0, 1, 0, 1], where=[True, True, False, False])
        self.assertEqual(ax.collections[0].get_paths()[0].vertices[:, 0].max(), 1)

    def test_grid_fields_and_contours(self):
        x, y = np.linspace(-1, 1, 5), np.linspace(-2, 2, 4)
        xx, yy = np.meshgrid(x, y)
        z = xx**2 + yy**2
        expected = z.copy()
        with self.assertRaisesRegex(ValueError, "compatíveis"):
            self.charts.surface(x, y, z[:-1])
        with self.assertRaisesRegex(ValueError, "mesma forma"):
            self.charts.quiver(x, y, xx, yy[:-1])
        with self.assertRaisesRegex(ValueError, "mesma forma"):
            self.charts.streamplot(x, y, xx, yy[:-1])
        with self.assertRaisesRegex(ValueError, "equally spaced"):
            self.charts.streamplot([0, 1, 2, 3, 5], y, xx, yy)
        fig, ax = self.charts.contour(x, y, z, levels=[1, 2], colorbar=True)
        np.testing.assert_array_equal(ax.collections[0].levels, [1, 2])
        self.assertEqual(len(fig.axes), 2)
        _, ax = self.charts.contourf(xx, yy, z, levels=[0, 1, 2, 5])
        self.assertTrue(ax.collections[0].filled)
        _, ax = self.charts.quiver(x, y, -yy, xx, c=z, colorbar=True)
        np.testing.assert_allclose(ax.collections[0].get_array(), z.ravel())
        fig, ax = self.charts.streamplot(x, y, np.ones_like(xx), np.ones_like(yy), color=z, colorbar=True)
        self.assertTrue(ax.collections[0].get_segments())
        self.assertEqual(len(fig.axes), 2)
        np.testing.assert_array_equal(z, expected)

    def test_cartesian_formatting_and_no_rc_leak(self):
        before = {name: matplotlib.rcParams[name] for name in
                  ("axes.facecolor", "figure.facecolor", "axes.prop_cycle", "font.size", "axes.grid")}
        style = ChartStyle(figsize=(6, 4), dpi=133, theme="dark", font_size=12,
                           grid_minor=True, palette=("orange", "cyan"), layout="constrained")
        fig, ax = self.charts.line(
            x=[-1, 0, 1], y=[-2, 0, 2], style=style, title="Série", xlabel="X", ylabel="Y",
            origin=True, hlines=[1], vlines=[-1], xlim=(-2, 2), ylim=(-3, 3),
            yscale={"value": "symlog", "linthresh": 0.1}, xformatter="{x:.1f}",
            annotations=[{"text": "zero", "xy": (0, 0)}],
        )
        fig.canvas.draw()
        self.assertEqual(fig.dpi, 133)
        np.testing.assert_array_equal(fig.get_size_inches(), [6, 4])
        self.assertEqual(ax.lines[0].get_color(), matplotlib.colors.to_rgba("orange"))
        self.assertEqual(ax.get_yscale(), "symlog")
        self.assertEqual(ax.get_xlim(), (-2, 2))
        self.assertEqual(ax.spines["left"].get_position(), "zero")
        self.assertEqual(len(ax.lines), 3)
        self.assertTrue(ax.xaxis.get_gridlines()[0].get_visible())
        self.assertTrue(ax.xaxis.get_minor_ticks()[0].gridline.get_visible())
        self.assertEqual(ax.texts[0].get_text(), "zero")
        self.assertEqual({name: matplotlib.rcParams[name] for name in before}, before)

    def test_mixed_projections_and_existing_axes(self):
        fig = plt.figure(layout="constrained")
        ax, pol, space = (fig.add_subplot(1, 3, index, projection=projection)
                          for index, projection in enumerate(("rectilinear", "polar", "3d"), 1))
        ax.set_prop_cycle(color=["teal"])
        for _ in range(2):
            self.assertEqual(self.charts.line(x=[0, 1], y=[1, 2], ax=ax), (fig, ax))
        self.assertEqual(len(ax.lines), 2)
        self.assertEqual(ax.lines[0].get_color(), "teal")
        self.assertEqual(self.charts.polar([0, 1], [1, 2], ax=pol), (fig, pol))
        self.assertEqual(self.charts.line3d(x=[0, 1], y=[1, 2], z=[0, 2], ax=space), (fig, space))
        self.assertEqual(len(fig.axes), 3)
        for invalid_axis in (ax, pol):
            with self.assertRaisesRegex(ValueError, "3d"):
                self.charts.line3d(x=[0, 1], y=[1, 2], z=[0, 2], ax=invalid_axis)
        with self.assertRaisesRegex(ValueError, "rectilinear"):
            self.charts.line(x=[0, 1], y=[1, 2], ax=space)
        with self.assertRaisesRegex(ValueError, "polar"):
            self.charts.polar([0, 1], [1, 2], ax=ax)
        self.assertTrue(plt.fignum_exists(fig.number))

    def test_3d_camera_scales_and_export(self):
        fig, ax = self.charts.scatter3d(
            x=[1, 3, 20], y=[1, 10, 100], z=[-6, 0, 5], c=[3, 4, 5], colorbar=True, cmap="plasma",
            xlabel="X", ylabel="Y", zlabel="Z", xlim=(1, 20), ylim=(1, 100), zlim=(-9, 9),
            yscale="log", zscale={"value": "symlog", "linthresh": 1}, aspect="auto",
            box_aspect=(1, 2, 3), elev=35, azim=20, roll=10, proj_type="ortho", s=24, alpha=0.6,
        )
        self.assertIsInstance(ax, Axes3D)
        self.assertEqual((ax.elev, ax.azim, ax.roll), (35, 20, 10))
        self.assertEqual(ax.get_zlabel(), "Z")
        self.assertEqual(ax.get_zlim(), (-9, 9))
        self.assertEqual(ax.get_yscale(), "log")
        self.assertEqual(ax.get_zscale(), "symlog")
        np.testing.assert_allclose(ax.get_box_aspect() / ax.get_box_aspect()[0], [1, 2, 3])
        self.assertEqual(ax.collections[0].get_alpha(), 0.6)
        ortho = ax.get_proj()
        ax.set_proj_type("persp")
        self.assertFalse(np.allclose(ax.get_proj(), ortho))
        self.charts.line3d(x=[1, 20], y=[1, 100], z=[0, 3], ax=ax, azim=65, label="Trajetória", legend=True)
        self.assertEqual((ax.elev, ax.azim, ax.roll), (35, 65, 10))
        self.assertEqual(ax.get_legend().get_texts()[0].get_text(), "Trajetória")
        for fmt, signature in (("png", b"\x89PNG\r\n\x1a\n"), ("svg", b"<svg")):
            target = io.BytesIO()
            fig.savefig(target, format=fmt, dpi=150)
            self.assertIn(signature, target.getvalue()[:4096])

    def test_3d_surfaces_keep_explicit_grid_resolution(self):
        x, y = np.linspace(-1, 1, 53), np.linspace(0, 2, 52)
        xx, yy = np.meshgrid(x, y, sparse=True)
        z = xx**2 + yy**2
        fig, ax = self.charts.surface(xx, yy, z, colorbar=True)
        fig.canvas.draw()
        self.assertEqual(len(ax.collections[0].get_paths()), (len(x) - 1) * (len(y) - 1))
        self.assertEqual(len(fig.axes), 2)
        fig, ax = self.charts.wireframe(x, y, z, rcount=12, ccount=9)
        fig.canvas.draw()
        self.assertGreater(len(ax.collections[0].get_segments()), 0)
        self.assertLess(len(ax.collections[0].get_segments()), len(x) + len(y))
        for method in (self.charts.contour3d, self.charts.contourf3d):
            fig, ax = method(x, y, z, levels=[0, 1, 5], colorbar=True)
            fig.canvas.draw()
            self.assertEqual(ax.name, "3d")

    def test_3d_functions_vectors_bars_and_triangles(self):
        fig, ax = self.charts.function3d(lambda x, y: 3, x_domain=(0, 1), y_domain=(0, 2),
                                         resolution=(4, 3), cmap="plasma")
        fig.canvas.draw()
        np.testing.assert_array_equal(ax.collections[0].get_array(), [3] * 6)
        _, ax = self.charts.parametric3d(np.cos, np.sin, lambda t: t, domain=(0, 2), points=5)
        x, y, z = ax.lines[0].get_data_3d()
        np.testing.assert_allclose(z, np.linspace(0, 2, 5))
        np.testing.assert_allclose(x**2 + y**2, 1)
        fig, ax = self.charts.quiver3d([0, 1], 0, 0, 2, 0, 1, length=2, normalize=True,
                                       c=[0.1, 0.9], colorbar=True)
        fig.canvas.draw()
        self.assertEqual(len(ax.collections[0].get_segments()), 6)
        np.testing.assert_array_equal(ax.collections[0].get_array(), [0.1, 0.9] * 3)
        fig, ax = self.charts.bar3d([0, 1], 0, 0, 0.3, 0.7, [2, 4], c=[2, 4], colorbar=True)
        fig.canvas.draw()
        self.assertEqual(len(ax.collections[0].get_paths()), 12)
        np.testing.assert_array_equal(ax.collections[0].get_array(), [2] * 6 + [4] * 6)
        fig, ax = self.charts.trisurf(x=[0, 2, 0, 0.6], y=[0, 0, 2, 0.4], z=[1, 2, 3, 2], colorbar=True)
        fig.canvas.draw()
        self.assertEqual(len(ax.collections[0].get_paths()), 3)
        self.assertEqual(len(fig.axes), 2)

    def test_figure_cleanup_on_drawing_and_formatting_errors(self):
        charts = self.charts
        fig, ax = plt.subplots()
        expected = set(plt.get_fignums())
        for current_ax in (None, ax):
            for options in ({"linewidth": "invalid"}, {"annotations": [{"xy": (1, 1)}]},
                            {"colorbar": True}, {"legend": True, "legend_options": {"loc": "invalid"}}):
                with self.subTest(ax=current_ax, options=options), self.assertRaises((ValueError, TypeError)):
                    charts.line(x=[0, 1], y=[0, 1], ax=current_ax, label="A", **options)
                self.assertEqual(set(plt.get_fignums()), expected)
        with self.assertRaisesRegex(RuntimeError, "falha"):
            with patch.object(Figure, "add_subplot", side_effect=RuntimeError("falha")):
                charts.line(x=[0, 1], y=[0, 1])
        self.assertEqual(set(plt.get_fignums()), expected)
        self.assertTrue(plt.fignum_exists(fig.number))

    def test_uncolored_scatter_cannot_request_colorbar(self):
        with self.assertRaisesRegex(ValueError, "escala de cores"):
            self.charts.scatter(x=[0, 1], y=[1, 2], colorbar=True)
        self.assertEqual(set(plt.get_fignums()), self.figures_before)

    def test_import_and_plot_do_not_select_a_backend(self):
        with patch.object(matplotlib, "use", side_effect=AssertionError("mudança de backend")):
            backend = matplotlib.get_backend()
            self.charts.line(x=[0, 1], y=[1, 2])
            self.assertEqual(matplotlib.get_backend(), backend)


if __name__ == "__main__":
    unittest.main()
