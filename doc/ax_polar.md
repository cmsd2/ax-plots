### Function: ax_polar (expr, [var, lo, hi])

Plot r(θ) curves in polar coordinates as interactive Plotly.js charts. Standalone function (like `ax_plot2d`).

Calling forms:

- `ax_polar(expr, [θ, lo, hi], options)` — single expression
- `ax_polar([expr_1, ..., expr_n], [θ, lo, hi], options)` — multiple expressions

#### Examples

```maxima
/* Cardioid */
ax_polar(1 + cos(θ), [θ, 0, 2*%pi])$

/* Rose curve */
ax_polar(sin(3*θ), [θ, 0, 2*%pi], color="red", title="Rose Curve")$

/* Multiple curves */
ax_polar(
  [1 + cos(θ), 1 - cos(θ)],
  [θ, 0, 2*%pi],
  title="Cardioids"
)$

/* Spiral */
ax_polar(θ/10, [θ, 0, 6*%pi], title="Archimedean Spiral")$
```

#### Style Options

| Option | Default | Description |
|--------|---------|-------------|
| `color` | auto | Line color |
| `line_width` | 2 | Line width in pixels |
| `dash` | `"solid"` | Line style: `"solid"`, `"dot"`, `"dash"`, `"dashdot"` |
| `name` | auto | Legend entry |
| `opacity` | 1.0 | Trace opacity |
| `nticks` | 500 | Sampling resolution |

#### Layout Options

| Option | Description |
|--------|-------------|
| `title` | Plot title |
| `showlegend` | Show legend (`true`/`false`) |
| `width` | Fixed plot width in pixels |
| `height` | Fixed plot height in pixels |
| `autosize` | `true` drops the default size so the plot fills its container |
| `margin` | Plot margins in pixels: a number, or `[l, r, t, b]` |
| `legend_position` / `legend_orientation` / `legend_title` | Legend placement and heading; see `ax_draw2d` |
| `title_font_size` / `title_x` / `title_align` | Title styling; see `ax_draw2d` |
| `colorway` | Colour sequence for traces without an explicit `color` |
| `layout_raw` | JSON object string merged into the Plotly layout; see `ax_draw2d` |
| `plot_bgcolor` | Plot-area background color (default `"white"`) |
| `paper_bgcolor` | Outer figure background color (default `"white"`) |
| `theme` | `"light"` (default) or `"dark"`: background, grid, axis and text colours |

Options are written and applied as in `ax_draw2d`.  To give an option
whose name is also one of your variables, quote it (see Variable Names
under `ax_draw2d`).

See also: `ax_plot2d`, `ax_draw2d`
