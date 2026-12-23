# Changelog

Notable changes to ax-plots.  The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/) (in 0.x, a minor bump can break
compatibility).

## [Unreleased]

## [0.4.0] - 2026-12-23

### Added

- **Labels, arrows and polygons in `ax_draw3d`**: `label`, `vector` and
  `polygon` take a third coordinate and, inside `animate`, are redrawn for
  each frame.  Labels stay in front of surfaces.  Polygons may be concave.
- **`transform`** applies a map of the plane or of space to curves, surfaces,
  points, polygons, shapes, labels, arrows and graphs.  It takes the draw
  package's `[f1, f2, x, y]`, a matrix or a function, and can use the
  parameter of `animate`.
- **`aspect_ratio=[a, b, c]` in 3D** sets the relative lengths of the box's
  sides.

### Changed

- **`color` applies to surfaces**: `explicit`, `parametric_surface`,
  `implicit`, `ax_contour3d` and `ax_vector_field3d` in 3D ignored it and
  used the colorscale.  Now the object is that one colour, with no colour
  bar; `colorscale` still wins when both are given.  A `color` set at the
  top level for an earlier line now reaches a later surface too, so put it
  inside the line to keep the surface as it was.
- **`layout_raw` is merged key by key**: an object in it, such as `scene` or
  `xaxis`, replaced ax-plots' own whole, losing axis titles and colours.
  Now only the keys it gives change.  JSON that can't be read is an error,
  where it used to give a blank plot.

### Fixed

- **`aspect_ratio` works in 3D**: it was ignored.  `true` draws equal units
  on all three axes, and a value it can't use is an error.
- **Equal units hold with axis ranges and in animations**: `diagram=true` in
  3D used Plotly's equal units, which fit the data and ignore the axis
  ranges, so with a `zrange`, or in an animation in Aximar, units could
  differ several times over between axes.
- **`showscale` works on 3D surfaces**: it was ignored.

## [0.3.4] - 2026-12-15

### Changed

- **`implicit` draws a line trace**: a 2D `implicit` curve is now a
  `scatter` line through points on the curve, where it was a Plotly
  `contour` trace at level 0.  It takes `line_width` and `dash` like
  `explicit`, gets a colour from the colour cycle unless `color` is set,
  and shows in the legend with the other traces.

### Fixed

- **Implicit curves are smooth near poles and tight turns**: Plotly found
  the curve from the 100 by 100 grid alone, placing each point where a
  straight line between two samples crosses zero, then smoothing the result
  with a spline.  Near a pole the expression is far from a straight line,
  so `x*(y - 0.1)/(x - 0.1) + y^2 = 1` came out with kinks and loops near
  the origin, a turn tighter than a grid cell was cut off, and the sign
  change across the pole was drawn as a line down `x = 0.1` (and down every
  pole of `tan(x) = y`).  ax-plots now traces the curve itself: it splits
  the cells the curve passes through, finds each point by bisection on the
  expression, leaves out poles and jumps, and traces a rational expression
  through its numerator.  On 40 random curves `x*(y - a)/(x - b) + c*y = d`
  the old trace put a third of its points off the curve, up to 64 grid
  cells away; the new one lies on it to within the 1000 by 1000 reference
  grid it was checked against.

## [0.3.3] - 2026-12-06

### Fixed

- **The figure path starts a line of its own again**: 0.3.2 printed it
  with `printf` so that `linel` couldn't wrap it, but unlike `print`,
  `printf` didn't start a fresh line, so text printed just before without
  a newline was joined to the path (`x = 3/var/...plotly.json`) and the
  path couldn't be read.

## [0.3.2] - 2026-12-06

### Changed

- **`explicit` samples evenly in log(x) on a log x axis**: with
  `logx=true` and a positive range, the samples are spaced evenly in
  log(x), as `plot2d` spaces them.  They used to be even in x, so on a
  range like 0.01 to 100 the first decade got a single segment.  Ranges
  that reach 0 or below keep even steps in x.

### Fixed

- **Plots print only the figure's path**: each sample with no value
  (`1/x` at `x = 0`, `log(0)`, a pole in a streamline's field) printed
  Maxima's error message, so a plot could fill a cell with
  `expt: undefined: 0 to a negative exponent.` lines.  Those samples are
  still gaps, now silently.  The path is printed with `printf`, so a short
  `linel` no longer wraps it.
- **An animation keeps going past a parameter value where the curve has
  no value**: `animate(explicit(log(k) + x, ...), [k, 0, 1])` failed with
  `log(0)`, because putting `k = 0` into the expression simplified it and
  signalled the error before any sample.  That frame is now all gaps.
- **Vector fields leave out points where the field is undefined**: a
  component with no value (a pole) was taken as 0, so `ax_vector_field(1,
  1/x, ...)` drew arrows along x at `x = 0`.  A complex component could
  still give a real length, and then the arrow had null coordinates and
  head angles, which Plotly rejects.  Those points now get no arrow, and in
  `ax_vector_field3d` all three components are 0 there (a complex one was
  written as null).
- **Vector field arrows point along the field when a range is reversed**:
  with `x` running from 1 to -1 the cell size came out negative and every
  arrow pointed backwards.
- **A branch an `if` doesn't take can't make a gap**: a sample put its
  value into the whole expression, which simplified every branch, so
  `explicit(if x <= 0 then 0 else log(x), x, -1, 1)` had a gap at `x = 0`
  (from `log(0.0)`), and `if x > 700 then 0 else exp(x)` had gaps wherever
  `exp` overflowed.  Samples now put the value into the conditions first
  and then into the chosen branch only.  Streamlines evaluate their field
  the same way.
- **Streamlines run backward for as long as forward**: each streamline is
  integrated forward from `t0` to `tf` and backward from its start, but the
  backward pass ran for `tf + t0` instead of `tf - t0`.  With the default
  `t_range = [0, 10]` the two agree; with `t_range = [5, 6]` the backward
  half ran 11 time units instead of 1, and a negative `t0` cut it short.
- **`ax_plot2d` options after the curves apply to them**: a style option
  applied only to the pairs after it, so `ax_plot2d(x^2, [x, -3, 3],
  color="red")`, the documented example, drew a curve in the default colour,
  and a trailing `nticks=` did nothing.  Options after the last pair now
  apply to every pair, as in `plot2d`; options between pairs still apply to
  the pairs after them.
- **`showscale` works on heatmaps**: `showscale=false` and `showscale=true`
  never reached an `ax_heatmap` trace (a test that could not pass hid the
  first and nothing handled the second), so a heatmap always showed
  Plotly's default colour bar.  Heatmaps now follow the option as contour
  plots do.
- **Plots keep every digit whatever `fpprintprec` is**: numbers went into
  the figure through `string()`, which prints `fpprintprec` digits, so with
  `fpprintprec: 4` set in a notebook every sample, grid point and range was
  cut to 4 digits.  `ax_draw2d`, `ax_draw3d` and `ax_polar` now bind
  `fpprintprec` to 0 while they build a figure.
- **Animations match the static plot where the curve has gaps**: with
  numerics loaded, an animated `explicit` is sampled for every frame at
  once by `compile_grid`, which took the real part of a complex value
  (`sqrt(x - k)` came out 0 where a static plot has a gap) and failed with
  a Lisp type error when a sample hit a pole or `log(0)`.  With numerics
  0.2.1 and earlier, the animation now samples each frame as a static plot
  does when any sample has no real value; numerics 0.2.2 and later write
  NaN for such a sample, and the fast path writes it as null.

## [0.3.1] - 2026-12-04

### Added

- **Calling conventions in the docs**: a section in the introduction sets
  out the rules the functions follow.  Draw objects take each variable and
  its range as separate arguments, as in `draw`; `ax_plot2d`, `ax_polar`
  and `animate` take a `[var, lo, hi]` list, as `plot2d` does.  Data comes
  x before y, labels come after the data, and option names are written
  unquoted unless a variable shares the name.

### Fixed

- **If-expressions plot as numbers**: a value such as `pdf_poisson(i, m)`
  with a slider for `m`, or a piecewise `explicit(if x > 0 then x else -x,
  ...)`, holds an `if` that only becomes decidable once a value is put in.
  These used to plot as nulls (empty bars, missing curves).  Plot values
  now take the branch Maxima's `if` would take, evaluating only the
  conditions, so the rest of the expression is not evaluated again.
- **`ax_bar` and `ax_histogram` check their data**: a height or data value
  with no numeric value is an error naming its index, as for `points` and
  `lines`, instead of a silent null.
- **Package locals no longer shadow user globals**: Maxima binds variables
  dynamically, so a user function called while a plot was drawn saw the
  package's locals (`a`, `n`, `h`, `c` and so on) in place of the user's
  globals of the same names.  Every local of a function that can be on the
  stack when user code runs is now named `_ax_...`.  The same applied to
  `legend_orientation = h`, whose `h` could read a caller's local; it is
  now compared quoted.
- **User globals named like options, objects or colours**: the package
  compared option names (`title`, `nticks`, ...), object names (`explicit`,
  `points`, ...) and colour names (`red`, ...) unquoted, so a global such
  as `title: "..."` made `'title = ...` silently do nothing.  They are now
  quoted throughout, including the name lists.  A call site still quotes
  an option name when a global of that name exists, e.g.
  `'title = "My plot"`, since Maxima evaluates the arguments first.  Draw
  objects are written unquoted, so a variable named after one (`points`,
  `lines`, `label`, ...) still breaks calls to it and needs another name.

## [0.3.0] - 2026-11-27

### Added

- **Graphs**: `ax_graph(positions, edges)` draws points joined by edges in
  `ax_draw2d` or `ax_draw3d`, with one trace per edge class (`[i, j, k]`)
  plus one for the vertices, instead of a trace per edge.  It takes the
  `[n, edges]` form of the permutations package's `pgrp_cayley_graph`, so
  a Cayley graph and `pgrp_spectral_layout` draw in one call.  It also
  draws graphs from Maxima's `graphs` package, `ax_graph(g)` or
  `ax_graph(g, positions)`, at their stored positions or a spring
  embedding (2D or 3D).  Options:
  `edge_colors`, `edge_names`, `vertex_color`, `vertex_labels`, and
  `marker_size = 0` for edges alone.
- **Plots of graphs hide their axes**: a plot holding only `ax_graph`
  objects hides axes, grid and legend and keeps equal scales.  In 3D this
  is the new `diagram=true`, which also works on other 3D plots.

### Fixed

- **Animations play smoothly**: an animated object's legend name changed at
  every frame (`sin(0.5*x)`, `sin(0.6*x)`, ...), so the legend changed width
  and the plot jumped sideways; it's now the expression with the parameter
  (`sin(k*x)`) unless `name` is given.  Animated lines tore between frames,
  because Plotly dropped a different set of points from each frame's line and
  the tween paired them wrongly; animated lines now keep every point.  2D
  animations of curves and points play without redrawing the plot at each
  frame.

## [0.2.1] - 2026-11-03

### Fixed

- **Transposed 2D grids**: `implicit` (2D), `explicit` (3D surfaces),
  `ax_contour`, `ax_contour3d` and the expression form of `ax_heatmap`
  sampled z with x on the outer index, so Plotly drew f(y, x) instead of
  f(x, y), mapped through the two axis ranges.  Curves and surfaces of
  functions that are not symmetric in x and y came out wrong.

## [0.2.0] - 2026-10-19

### Added

- **Labels, arrows and polygons** (2D), with the draw package's calling
  forms: `label([text, x, y], ...)`, `vector([x, y], [dx, dy])` and
  `polygon([[x, y], ...])`.  Label options: `font_size`, `font_color`,
  `font_family`, `label_alignment`, `label_valign`, `label_angle`,
  `label_orientation` and `label_offset` (pixel offset).
- **Shapes** (2D): `rectangle`, `ellipse` (including sectors), `hline` and
  `vline`, drawn above or below the data with `layer`.
- **Arrowheads on curves**: `head_end`, `head_start` and `head_count` on
  `lines`, `explicit` and `parametric`, sized with `head_size`, pointing
  along the curve (`head_direction="tangent"`) or its overall direction
  (`"chord"`).
- **Snake and zigzag decorations** on curves: `decoration`, with
  `decoration_wavelength`, `decoration_amplitude`, `decoration_pre` and
  `decoration_post`.
- **Per-object options**: style options given inside an object apply to it
  only, e.g. `lines(xs, ys, color="red")`.  Per-object `showlegend`,
  `hoverinfo`, `hover_text` and `legendgroup`.
- **Lists and `group()`**: arguments can be lists of objects, so
  `ax_draw2d(objs, ...)` replaces `apply(ax_draw2d, ...)`;
  `group(obj, ..., opt=val)` applies options to the objects in it.
- **`animate()` for labels, arrows and shapes** (2D).  A label whose text
  is a float, such as the animation parameter, shows 3 significant figures.
- **Diagrams**: `diagram=true` (no axes, grid, legend or hover; equal
  scales; fitted height) and `height=fit`.
- **`theme="dark"`** (2D, 3D, polar).
- **`filled_func`** on `explicit`: fill to y = 0 or between two curves.
- **Layout options**: `margin`, numeric `aspect_ratio`, `constrain`,
  `autosize`, `legend_position`, `legend_orientation`, `legend_title`,
  `title_font_size`, `title_x`, `title_align`, `colorway`, `line_shape`,
  tick values / text / format, reversed axes and zero lines.
- **Raw Plotly**: `ax_trace(json)` adds a trace and `layout_raw=json`
  merges into the layout, for anything not wrapped yet.
- **CI** runs the tests with and without `numerics` and `reactive`.
- **Documentation** for `animate`, reactive plots, `ax_box`, `ax_violin`,
  `ax_pie`, `ax_error_bar`, and the 3D objects `parametric_surface`,
  `implicit`, `ax_contour3d` and `ax_vector_field3d`.

### Changed

- **Reactive signal metadata is read by key**, so ax-plots needs `reactive`
  at commit `897a88b` or later (keyed `signal_meta`).
- **Non-numeric data values** in `lines` and `points` are an error naming
  the object, axis and index, instead of a silent gap.  `false`, `inf`,
  `minf`, `und` and `ind` still mark intentional gaps.
- **Polar plots**: the plot area's background follows `plot_bgcolor`.
- **`loop` is an error.**  It was accepted for animations but never
  implemented; an animation plays once per press of the play button.

### Fixed

- Exact numeric constants such as `%pi/2` or `atan(3)` were written as
  `null` (a gap), in data and in `xrange` / `yrange`.
- `colorscale` (and any option not in the default style) was ignored.
- Quotes and backslashes in strings were not escaped in the JSON output.
- `aspect_ratio=false` still locked the aspect ratio.
- Curve arrowheads: a light rim around heads, heads drawn faded, and gaps
  in lines that carry heads.
- Slider labels showed 0 as `0.000e+0`.

## [0.1.0] - 2026-04-16 to 2026-06-04

The first version, unchanged in number while these were added:

- `ax_draw2d` and `ax_draw3d` with `explicit`, `parametric`, `points`,
  `lines` and `implicit`; `ax_plot2d`; `ax_polar`; `ax_contour`,
  `ax_heatmap`, `ax_bar`, `ax_histogram`, `ax_box`, `ax_violin`, `ax_pie`,
  `ax_error_bar`, `ax_vector_field` and `ax_streamline`.
- Help-system index for `?` and `??`.
- `numerics` ndarrays accepted wherever lists are.
- Log-scale axes and background colour options.
- `animate()` for curves and surfaces, with a fast path through
  `numerics`' `compile_grid` when it is installed.
- Reactive views: plots containing `reactive` signals carry `_reactive`
  metadata, so a host can show widgets and redraw the plot.

[Unreleased]: https://github.com/cmsd2/ax-plots/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/cmsd2/ax-plots/compare/v0.3.4...v0.4.0
[0.3.4]: https://github.com/cmsd2/ax-plots/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/cmsd2/ax-plots/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/cmsd2/ax-plots/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/cmsd2/ax-plots/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/cmsd2/ax-plots/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/cmsd2/ax-plots/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/cmsd2/ax-plots/compare/a721119...v0.2.0
[0.1.0]: https://github.com/cmsd2/ax-plots/commits/a721119
