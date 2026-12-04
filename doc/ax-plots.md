# Package ax-plots

## Introduction to ax-plots

Interactive Plotly.js plotting for Maxima via Aximar. Provides functions that
reuse Maxima's `draw` package object syntax (`explicit`, `parametric`, `points`,
`implicit`, `label`, `vector`, `polygon`, `rectangle`, `ellipse`) and add new
objects (`lines`, shapes, charts and fields) for data plotting.  Plots can be
animated with `animate`, and can depend on interactive parameters from the
`reactive` package.  Renders with Plotly instead of gnuplot.  Lists and ndarrays
(from the `numerics` package) are accepted transparently.

To use the package:

```
load("ax-plots");
```

## Calling Conventions

Draw objects inside `ax_draw2d` and `ax_draw3d` take each variable and its
range as separate arguments, as in Maxima's `draw` package:
`explicit(expr, x, lo, hi)`, `ax_contour(expr, x, xlo, xhi, y, ylo, yhi)`.
The standalone functions `ax_plot2d` and `ax_polar` take a range list, as
`plot2d` does: `ax_plot2d(expr, [x, lo, hi])`.  `animate` takes its
parameter the same way, `[param, lo, hi]`.

Data comes x before y: `points(xs, ys)`, `lines(xs, ys)`,
`ax_error_bar(xs, ys, y_errors)` and `ax_bar(categories, values)`, whose
categories are its x-axis.  `ax_plot2d` is the exception: it takes (y, x)
pairs, what to plot and then its domain, the same order as an expression
and then its range.

Labels come after the data they name and can be left out:
`ax_pie(values, labels)`, `ax_box(data, category)`,
`ax_violin(data, category)` and `ax_heatmap(z, x_labels, y_labels)`.

Options are written `name = value`.  At the top level, style options such
as `color` apply to the objects after them, and layout options such as
`title` apply to the whole plot; inside an object, options apply to it
alone (see Per-object Options under `ax_draw2d`).  Write option names unquoted, unless
you have a variable of the same name: then quote the name, as in
`'title = "My plot"` (see Variable Names under `ax_draw2d`).

## 2D Plotting

<!-- include: ax_plot2d.md -->
<!-- include: ax_draw2d.md -->
<!-- include: ax_polar.md -->

## 3D Plotting

<!-- include: ax_draw3d.md -->

## Animation and Interaction

<!-- include: ax_animate.md -->
<!-- include: ax_reactive.md -->

## Statistical Charts

<!-- include: ax_bar.md -->
<!-- include: ax_histogram.md -->
<!-- include: ax_heatmap.md -->
<!-- include: ax_box.md -->
<!-- include: ax_violin.md -->
<!-- include: ax_pie.md -->
<!-- include: ax_error_bar.md -->

## Field Plots

<!-- include: ax_contour.md -->
<!-- include: ax_vector_field.md -->
<!-- include: ax_streamline.md -->

## Graphs

<!-- include: ax_graph.md -->
