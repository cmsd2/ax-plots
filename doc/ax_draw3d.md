### Function: ax_draw3d ([args])

Draw 3D interactive plots using Plotly.js with WebGL rendering. Produces rotatable, zoomable 3D charts.

#### Supported Draw Objects

| Object | Syntax | Description |
|--------|--------|-------------|
| `explicit` | `explicit(expr, x, xlo, xhi, y, ylo, yhi)` | A surface z=f(x,y) |
| `points` | `points([[x1,y1,z1],...])` or `points(xs, ys, zs)` | 3D scatter points |
| `lines` | `lines([[x1,y1,z1],...])` or `lines(xs, ys, zs)` | 3D line plot from data |
| `parametric` | `parametric(x(t), y(t), z(t), t, t0, t1)` | A space curve |
| `parametric_surface` | `parametric_surface(x(u,v), y(u,v), z(u,v), u, u0, u1, v, v0, v1)` | A parametric surface |
| `implicit` | `implicit(f(x,y,z) = c, x, x0, x1, y, y0, y1, z, z0, z1)` | The surface where the equation holds (an isosurface) |
| `ax_contour3d` | `ax_contour3d(expr, x, x0, x1, y, y0, y1)` | A surface z = f(x,y) with contour lines, projected onto the floor |
| `ax_vector_field3d` | `ax_vector_field3d(Fx, Fy, Fz, x, x0, x1, y, y0, y1, z, z0, z1)` | Cones showing a vector field on a grid |
| `ax_graph` | `ax_graph([[x1,y1,z1],...], [[i,j],...])` or `ax_graph(g)` | A graph: points joined by edges, a trace per edge class, or a `graphs` package graph (see `ax_graph`) |
| `animate` | `animate(object, [param, lo, hi])` | Any of the above over a parameter (see `animate`) |
| `label` | `label([text, x, y, z], ...)` | Text at a point |
| `vector` | `vector([x, y, z], [dx, dy, dz])` | Arrow from (x, y, z) to (x+dx, y+dy, z+dz) |
| `polygon` | `polygon([[x1,y1,z1],...])` or `polygon(xs, ys, zs)` | Filled flat polygon (closed automatically) |
| `ax_trace` | `ax_trace(json_string)` | A raw Plotly trace, emitted verbatim |

#### Examples

```maxima
/* 3D surface */
ax_draw3d(explicit(sin(x)*cos(y), x, -%pi, %pi, y, -%pi, %pi))$

/* 3D scatter */
ax_draw3d(points([[1,1,1],[2,2,4],[3,3,9]]), marker_size=5)$

/* 3D scatter with separate coordinate arrays */
ax_draw3d(points([1,2,3], [4,5,6], [7,8,9]))$

/* 3D line plot from data */
ax_draw3d(lines([[0,0,0],[1,1,1],[2,0,2]]))$

/* 3D line from separate arrays (e.g. ndarrays) */
t : np_linspace(0, 6.28, 200)$
ax_draw3d(lines(np_cos(t), np_sin(t), np_scale(0.1, t)))$

/* With options */
ax_draw3d(
  explicit(x^2 - y^2, x, -2, 2, y, -2, 2),
  title="Saddle Surface",
  colorscale="Viridis"
)$

/* Space curve and parametric surface (a torus) */
ax_draw3d(parametric(cos(t), sin(t), t/5, t, 0, 6*%pi))$
ax_draw3d(parametric_surface((2 + cos(v))*cos(u), (2 + cos(v))*sin(u), sin(v),
                             u, 0, 2*%pi, v, 0, 2*%pi))$

/* Implicit surface: a sphere */
ax_draw3d(implicit(x^2 + y^2 + z^2 = 1, x, -1.2, 1.2, y, -1.2, 1.2, z, -1.2, 1.2))$

/* Contour lines on a surface, and a 3D vector field */
ax_draw3d(ax_contour3d(sin(x)*cos(y), x, -%pi, %pi, y, -%pi, %pi))$
ax_draw3d(ax_vector_field3d(-y, x, z/2, x, -1, 1, y, -1, 1, z, -1, 1))$
```

Grid sizes are limited to keep the plots responsive; a value above the
limit falls back to the default.  `nticks` is at most 200 for surfaces
(default 50) and at most 50 for `implicit` (default 20); `ngrid` is at most
15 for `ax_vector_field3d` (default 8, so 512 cones).  `normalize=true` draws
all cones the same size.  A grid point where any component of the field has
no value gets a zero vector.

As in `ax_draw2d`, arguments may be lists of objects, and
`group(obj, ..., opt=val, ...)` applies options to the objects in it only.

#### Labels, Arrows and Polygons

`label`, `vector` and `polygon` are written as in `ax_draw2d`, with a third
coordinate.  A tangent plane and normal, with units the same length on every
axis:

```maxima
ax_draw3d(
  explicit(1 - (x^2 + y^2)/2, x, -1, 1, y, -1, 1, color="lightblue"),
  /* 0.02 above the surface: two at the same depth show through each other */
  polygon([[0,-1/2,1.145], [1,-1/2,0.645], [1,1/2,0.645], [0,1/2,1.145]], color="green"),
  vector([1/2, 0, 7/8], [0.4, 0, 0.8], color="red"),
  label(["n", 0.95, 0, 1.75], font_size=18, color="red"),
  aspect_ratio=true
)$
```

- `label` takes the same options as in 2D.  A label always faces the reader
  and stays in front of the surfaces.
- `vector` is a line with a cone at its end.  The cone is 0.15 of the
  arrow's length, times `head_size`; `head_both=true` puts one at each end
  and `head_style=0` leaves it off.  The other `head_style` shapes are 2D
  only.  The cone is built in data units, so it leans if the axes have
  different scales; `aspect_ratio=true` keeps it round.
- `polygon` fills with `fill_color`, or with `color` at half opacity.
  `color`, `line_width` and `dash` set the outline, `line_width=0` hides it,
  and `transparent=true` draws the outline only.  It may be concave, but its
  vertices should lie in one plane.
- Labels and arrows are never in the legend.  A polygon is when it has a
  `name`.
- For many arrows on a grid, use `ax_vector_field3d`.

#### Transforms

`transform` applies a map of space to `explicit`, `parametric`,
`parametric_surface`, `points`, `lines`, `label`, `vector`, `polygon` and
`ax_graph` objects.  It takes the forms `ax_draw2d` does, with three
coordinates: `[f1, f2, f3, x, y, z]`, a 3 by 3 matrix, a function or a
`lambda`.

```maxima
bump: exp(-x^2 - y^2)$
ax_draw3d(
  explicit(bump, x, -2, 2, y, -2, 2, color="lightblue"),
  explicit(bump, x, -2, 2, y, -2, 2, color="orange",
           transform=[x, y*cos(1) - z*sin(1), y*sin(1) + z*cos(1) + 2, x, y, z]),
  aspect_ratio=true
)$
```

See Transforms in `ax_draw2d` for the rules both share.

#### Colour of Surfaces

Surfaces, isosurfaces and `ax_vector_field3d` cones are coloured by value,
through `colorscale`, with a colour bar.  `color` instead makes the whole
object one colour and drops the bar.  Given both, `colorscale` wins.
`showscale=true` or `false` shows or hides the bar.

Like any option, a `color` before a surface at the top level applies to it.
Write `color` inside the object it is meant for to leave the surface alone.

#### Scale

Plotly draws the three axes with equal units, unless one side of the box
would be more than four times another; then it draws a cube.
`aspect_ratio=true` keeps the units equal always, including with an `xrange`,
`yrange` or `zrange` and through an animation.
`aspect_ratio=[a, b, c]` sets the relative lengths of the box's sides
instead, to stretch one axis.

#### Style Options

| Option | Default | Description |
|--------|---------|-------------|
| `color` | auto | Trace color; makes a surface one colour (see Colour of Surfaces) |
| `opacity` | 1.0 | Trace opacity |
| `colorscale` | none | Surface colorscale (e.g. `"Viridis"`, `"Hot"`) |
| `showscale` | auto | Show/hide the colour bar |
| `fill_color` | none | Polygon fill |
| `line_width` / `dash` | 2 / `"solid"` | Lines, arrows and polygon outlines |
| `head_size` / `head_both` | 1 / false | Arrowhead scale; heads at both ends |
| `marker_size` | 6 | Marker size for scatter points |
| `marker_symbol` | `"circle"` | Marker shape |
| `name` | auto | Legend entry |
| `transform` | `none` | A map of space applied to the object (see Transforms) |
| `nticks` | 50 | Grid resolution (nticks x nticks) |

#### Layout Options

| Option | Description |
|--------|-------------|
| `title` | Plot title |
| `xlabel` / `ylabel` / `zlabel` | Axis labels |
| `xrange` / `yrange` / `zrange` | Axis ranges |
| `aspect_ratio` | `true` for equal units, `[a, b, c]` for the sides of the box, `false` for Plotly's choice (see Scale) |
| `showlegend` | Show legend |
| `width` | Fixed plot width in pixels |
| `height` | Fixed plot height in pixels |
| `autosize` | `true` drops the default size so the plot fills its container |
| `margin` | Plot margins in pixels: a number, or `[l, r, t, b]` |
| `legend_position` / `legend_orientation` / `legend_title` | Legend placement and heading; see `ax_draw2d` |
| `title_font_size` / `title_x` / `title_align` | Title styling; see `ax_draw2d` |
| `colorway` | Colour sequence for traces without an explicit `color` |
| `layout_raw` | JSON object string merged into the Plotly layout; see `ax_draw2d` |
| `logx` / `logy` / `logz` | Log-scale axes (`true`/`false`) |
| `plot_bgcolor` | Scene background color (default `"white"`; maps to `scene.bgcolor`) |
| `paper_bgcolor` | Outer figure background color (default `"white"`) |
| `theme` | `"light"` (default) or `"dark"`: background, grid, axis and text colours |
| `diagram` | `true` hides the axes, grid and legend and gives the three axes equal scales; the default for a plot of `ax_graph` objects alone. An explicit `showlegend` or `aspect_ratio` wins |

Options are written and applied as in `ax_draw2d`.  To give an option
whose name is also one of your variables, quote it (see Variable Names
under `ax_draw2d`).

See also: `ax_plot2d`, `ax_draw2d`, `ax_polar`, `draw3d`
