# Implicit curves: why the tracer is built the way it is

Status: **shipped** in [#34](https://github.com/cmsd2/ax-plots/pull/34).
Code: `$ax__implicit_paths` and `ax--join-paths` in `ax_plotting.lisp`,
`ax__implicit_zero_fn` and `ax__divides_by` in `ax-plots.mac`.
Evidence: [implicit-curves-ablation.py](implicit-curves-ablation.py).

`implicit(f = g, x, ..., y, ...)` draws the zero set of `f - g`. The simple
way to do that is one loop: sample the expression on a grid, run marching
squares, and put each point where a straight line between two samples
crosses zero. ax-plots did that until 0.3.3, by handing the grid to Plotly's
`contour` trace. The tracer that replaced it adds several mechanisms to
that loop. This doc gives the reason for each one, with the case that goes
wrong without it, and the reason for each constant's value. It also lists
three mechanisms that were removed because no case needed them.

## The simple loop, and how it fails

Plotly runs linear marching squares on the grid and smooths the result with
a spline. On `x*(y - 0.1)/(x - 0.1) + y^2 = 1` and `y = tan(x)` it went
wrong three ways:

1. Near a pole the expression is far from a straight line between samples,
   so the interpolated crossings land in the wrong place, and the spline
   turns the errors into kinks and loops.
2. The sign change across a pole looks like a zero to marching squares, so
   each pole is drawn as a line.
3. A turn tighter than a grid cell is cut off, as the curve is only located
   on grid lines.

On 40 random curves `x*(y - a)/(x - b) + c*y = d` over [-3, 3]², checked
against a 1000 × 1000 grid of the numerator (which has no pole):

| | Plotly contour | tracer |
| --- | --- | --- |
| drawn point farthest off the curve, median / worst case | 18 / 64 cells | 0.061 / 0.069 cells |
| share of drawn points more than half a cell off, median / worst case | 34% / 47% | 0 / 0 |

The tracer's 0.06 cells is below the reference grid's own spacing (0.1
cells).

## How the evidence was gathered

[implicit-curves-ablation.py](implicit-curves-ablation.py) makes copies of
the package, each with one mechanism turned off or one constant changed.
For each copy it runs the rtest suite and traces 25 probe curves, each
chosen to exercise one mechanism. It measures, in grid cells:

- **off**: how far the farthest drawn point lies from the true curve;
- **chord**: the same for segment midpoints;
- **gap**: how far the true curve gets from the nearest drawn point;
- **step**: the longest segment;
- **pieces**: the number of polylines.

The shipped code draws every probe with off and chord under 0.05 cells. Its
gap is under 0.2 cells on every probe except the two that show the known
limit below. Every number quoted from here on comes from one run of the
script; `--table` prints them all. Times are the total over the 25 probes,
relative to the shipped code; they come from 6 variants running at once,
so differences under about 10% are noise.

## The mechanisms kept

### Trace in Lisp, emit a line

The tracer needs f at points other than the grid samples (bisection, cell
centres, splits), so it has to run in Maxima, where f lives. It runs in
Lisp because the work is a tight loop over hash tables and arrays. The
result goes to Plotly as a `scatter` line with `false` between pieces, so
Plotly draws the computed points and nothing else.

### Bisection on f (8 halvings)

Each crossing on a cell side is found by bisecting f itself, then taking
the secant point inside the last bracket. Without it (`linear-interp`,
which keeps everything else) points come off the curve, and the pole test
below has nothing to measure:

| probe | shipped, off | linear interpolation, off |
| --- | --- | --- |
| `x^(1/5) = y` | 0.001 | 0.27 |
| `x^(1/3) = y` | 0.001 | 0.14 |
| parabola tip `x = 0.005 + 1000 y²` | 0 | 0.09 |
| `tan(x) = y` | 0 | 1088 (lines down the poles) |

It fails 6 rtests: the circle, `tan`, `floor`, the rational curve through
its 0/0 point, `sin(x)/x` and the `sqrt` domain edge.

8 halvings gives two windows of 4, which the pole test needs (next section).
Over a window of 4 a bracket on a zero where f has a slope shrinks |f| by
2⁻⁴. With 4 halvings (`bisect4`) each window is 2 halvings, over which a
cube-root zero shrinks |f| by only 2^(-2/3) = 0.63. That is too close to a
jump's 1 for any threshold to tell them apart: `bisect4` breaks
`x^(1/3) = y` and `x^(1/5) = y` in two, with gaps of 3.5 and 10 cells, and
fails the `tan` and `sqrt` rtests. 12 halvings (`bisect12`) changes no
probe and takes 13% longer. After 8 halvings the bracket is at most 1/1024
of a grid cell.

### Pole and jump test: |f| must shrink by 0.6 over the last 4 halvings

A sign change on a side is a zero, a pole, or a jump. The test compares
|f(lo)| + |f(hi)| after the 4th halving (`half`) with the same sum after
the 8th (`end`), and accepts the crossing only if `end ≤ 0.6 · half`.

| what lies in the bracket | end / half |
| --- | --- |
| a zero where f has a slope | 2⁻⁴ = 0.0625 |
| a zero like x^(1/3) | 2^(-4/3) = 0.40 |
| a zero like x^(1/5) | 2^(-4/5) = 0.57 |
| a zero like x^(1/7) | 2^(-4/7) = 0.67 (rejected) |
| a pole | over 1 (|f| grows) |
| a jump where f is flat | 1 |

0.6 sits just above the fifth root, so it accepts zeros up to that
flatness and rejects everything else it can. `ratio-0.4` breaks
`x^(1/5) = y` in two, with a 5.8-cell gap. `ratio-0.9` changes no probe,
but it lets bigger jumps through. Take a jump J on a side along which f
also changes by s·L. At 0.6 the test passes it only when J < 0.084·s·L,
and at 0.9 when J < 0.52·s·L. At 0.6 a jump that passes is under a tenth of
the rise across the small cell, so the riser it adds lies inside the steep
line it joins.

Without the test (`no-pole-test`) `tan(x) = y` gets a line down every pole,
and `floor(x) = y - 1/2` gets its risers back (four pieces become one).

### 4 × 4 sub-cells (SUB = 4)

Each grid cell the curve passes through is split into SUB × SUB small
cells, and marching squares runs on those. With SUB = 1 this is plain
marching squares with bisection. The worst values over the probes, leaving
out the two of the known limit:

| SUB | longest step | worst chord | worst gap | time | rtests failed |
| --- | --- | --- | --- | --- | --- |
| 1 | 1.41 cells | 5.1 (parabola tip) | 5.1 (parabola tip) | 0.57× | tight turn, parabola tip, near circles |
| 2 | 0.71 | 0.62 (near circles) | 1.8 (near circles) | 0.70× | near circles, `sin(x)/x` |
| **4** | **0.35** | **0.05** | **0.18** | **1×** | none |
| 8 | 0.18 | 0.03 | 0.09 | 1.84× | none |

On a 600-pixel plot a cell of the default 100 × 100 grid is 6 pixels wide,
so SUB = 4 keeps every drawn segment within 0.3 pixels of the curve. SUB = 8
halves errors that are already below a pixel and nearly doubles the time.
SUB = 2 merges two circles 0.006 apart into one loop (the "near circles"
probe, a gap of 0.12 grid cells), because it can't see between them.

### Following the curve into neighbouring cells

A grid cell is traced if its corners change sign. A curve can also enter a
cell whose corners all have the same sign, by poking in through one side
and leaving through the same side. After tracing a cell, each side whose
small-cell pieces change sign marks the neighbour across it for tracing.
Without this (`no-neighbours`), the tip of `x = 0.005 + 1000 y²` is cut
off 4.3 cells short: the tip pokes 5 cells into a row of cells whose
corners are all negative. The same variant leaves a 39-cell gap in
`tan(x) = y` over y ∈ [-30, 30], where the branches climb the poles through
cells whose corners don't change sign.

### Splitting cells where f has no value (DEPTH = 4)

A small cell with a corner where f has no value, whose other corners change
sign, is split in four, up to DEPTH times. The curve then gets within 1/64
of a grid cell of where f is undefined. This was added after the ablation
found `sin(x)/x = y` on [-6, 6] stopping half a cell short of (0, 1). With
an even SUB, the middle of a symmetric range lies on a small-cell line, so
`x = 0` is a line of corners with no value, and every small cell touching
it was dropped. The `sin(x)/x` rtest checks the gap is now 1/64 of a cell.
Without the split (`no-novalue-split`, `depth0`) it is 1/4, and with
DEPTH = 2 it is 1/16; both fail that test. DEPTH = 6 changes no probe.

The split needs the other corners to change sign, so that it refines only
where the curve is. A rule that split every cell with a corner lacking a
value drew the same curves on six functions with a domain edge
(`sqrt(x) = y`, `sqrt(1 - x² - y²) = 0.5`, `log(x*y) = 1` and others). It
took 3× as long, because it refined the whole edge of the domain.

### Saddle cells: the sign of f at the centre

When all four sides of a small cell change sign, the curve passes through
it twice, and the corners alone can't say which pairs of crossings join.
The tracer evaluates f at the centre of the cell (one extra evaluation,
for these cells only) and joins the crossings that cut off the corners
whose sign differs from the centre's.

The textbook rule uses the mean of the four corners in place of f at the
centre (`saddle-corner-mean`). On two circles 0.006 apart, closer than a
small cell, it merges them into one loop with 8 small diamonds along the
neck, in both mirror orientations: 9 pieces and a chord error of 6 cells
where the answer is 2 loops. A fixed choice is right for one orientation
and wrong for the other (`saddle-always-a`, `saddle-always-b`). The centre
value gives 2 loops in both, and an rtest checks both. Splitting saddle
cells down to DEPTH and using the mean at the bottom (`saddle-split`) also
gives 2 loops, with more code.

### Naming sides by their midpoints

Two cells that share a side must use the same crossing on it, so that
their pieces join. Each side is named by an integer made from the sum of
its end coordinates on the fine lattice, which is twice its midpoint. Two
sides of a quadtree with the same midpoint and direction have different
lengths, and a side of length 2^k starts at a multiple of 2^k, so no two
sides share a name. Integer names make the crossing cache and the join
exact, with no floating-point comparison.

### Joining loose ends within a quarter of a lattice step

Where a cell was split and its neighbour was not, the neighbour's side and
the split cell's half side hold the same crossing under two names. The
pieces then come out with loose ends at the same point. Ends that lie
within a quarter of a lattice step (1/256 of a grid cell) are joined.
Without this (`no-end-join`), `sin(x)/x = y` comes out as 10 pieces where
it should be 2, and the `sin(x)/x` rtest counts the pieces.

The two estimates of one crossing each lie inside a final bisection
bracket around the same zero, at most 1/16 of a lattice step wide, so a
quarter of a step leaves 4× margin. In practice they agree exactly: on 10
curves with points where f has no value, all 20 joins paired identical
points. The first version joined ends
within a whole step. That is the length of the shortest pieces, so it
sometimes joined the far end of one: on `sin(x)/x = y` one side of the
curve stopped a step short of the other (`join-full-step` fails that
rtest).

### Tracing a rational expression through its numerator

If f is a rational function of x and y that divides by one of them, the
tracer uses the numerator of f in lowest terms. The numerator has no pole,
and at a point where f is 0/0 (like (0.1, 0.1) for
`x*(y - 0.1)/(x - 0.1)`) the curve passes through it like any other.
Without it (`no-numerator`) that example has a 1.3-cell gap at
(0.1, 0.1), and `(y - 0.1)/(x - 0.1) = 1` breaks in two there. Two guards
decide when to use it:

- **f must divide by x or y as written** (`ax__divides_by`). It isn't
  enough that `rat` leaves a denominator: `rat` cancels
  `(x² - y²)/(x - y)` to `y + x`, so a denominator test
  (`rat-denominator`) misses it, and the curve keeps a gap where it crosses
  x = y. A polynomial never divides, so it keeps the form it was written
  in. Using the numerator for everything (`always-numerator`) expands
  `(x - 1)^10 + (y - 1)^10 = 1e-15`, whose expanded terms cancel each
  other: a closed curve comes out as 9 open pieces, with points a cell
  off.
- **`rat`'s variables must be x and y themselves, or free of them.** For
  `sin(x)/x - y`, `rat` treats `sin(x)` as a variable and gives the
  numerator `sin(x) - x*y`, which is also zero on the whole line x = 0
  (`no-ratvar-guard`: a false line, 25 cells off the curve). For
  `y - 1/tan(x)` it gives `y*tan(x) - 1`, which has a pole where the curve
  crosses y = 0, cutting it there. The guard has a cost:
  `x*(y - 0.1)/(sin(x) - 0.1) + y² = 1` would have been drawn better through
  its numerator. A false line is worse than a gap, and without x and y as
  the only variables nothing shows which case applies.

The `errcatch` around `rat` has no failing case behind it: `rat` accepted
every input tried (relations, `and`, Taylor series, strings, matrices,
large bigfloats). It stays because `rat` runs on whatever the user wrote,
and an error there would stop a plot that can be drawn without the
numerator.

## Mechanisms removed

These were in the first version of #34. Each was removed because turning
it off changed no rtest, no probe and no soak-test case.

- **Splitting cells with both accepted and rejected crossings.** It was
  meant to close the gap where a curve runs into a pole or through a 0/0
  point. Putting it back (`with-mixed-split`) changes nothing, nor does it
  shorten the gap on `(y - 0.1)/(x - 0.1) = 1` with the numerator turned
  off (0.245 cells at DEPTH = 4, 0.246 at 0). Near such a point the zero
  and the pole cross the same small-cell sides, so their sign changes
  cancel and there is nothing for a split to find: the known limit below.
  The numerator transform fixes the rational case.
- **A second pole test**, rejecting a crossing where `end` exceeded half of
  |f| at the side's two ends. It came first, for `floor`; the ratio test,
  added for jumps with sloping sides, covers it (`endpoint-test-only`,
  which keeps only this test, also passes everything). It is the weaker
  test: it passes jumps up to 0.99·s·L, where the ratio test stops at
  0.084·s·L.
- **Leaving expressions with `if` alone**, and **`keepfloat: true`** in the
  numerator transform. `rat` treats an `if` expression as one variable, so
  the variable guard already leaves it alone. Without `keepfloat`, `rat`
  replaces each float by a nearby rational, which moves the curve by about
  10⁻¹⁵ of its size.

## Known limits

- **A branch that runs up a pole of an expression that isn't rational**
  (`tan`, `x*(y - 0.1)/(sin(x) - 0.1)`) stops where it comes within about a
  quarter of a grid cell of the pole. The zero and the pole then cross the
  same sides, and their sign changes cancel. `tan(x) = y` over
  y ∈ [-30, 30] has a gap of about one cell at each pole; over [-100, 100]
  the branches stop at |y| ≈ 65. A larger `nticks` follows them further.
  Fixing this needs the tracer to find a pole between corners of the same
  sign.
- **Zeros flatter than x^(1/5)** are taken for jumps, which leaves a gap at
  that point.
- **Features smaller than a small cell** can be missed: a loop, or a strip
  between two curves, narrower than a quarter of a grid cell and lying
  between lattice points. Where the corners do show four sign changes, the
  saddle rule handles it.
- **Complex values** count as no value, so a complex-valued expression draws
  nothing.

## How Maxima's own plotters compare

Maxima has two implicit-curve plotters of its own, and wxMaxima has none:
its `wxdraw2d` passes everything to `draw` with a PNG or SVG terminal, and
`wxplot2d` and `wximplicit_plot` pass everything to `plot2d`
(`implicit_plot` is now an alias for `plot2d`). The sheet below draws eight
of the curves above with each, on the same ranges. In each triple, `draw2d`
is on the left, `plot2d` in the middle and ax-plots on the right.
[implicit-curves-comparison.mac](implicit-curves-comparison.mac) renders
the two Maxima panels.

![draw2d, plot2d and ax-plots on eight implicit curves](implicit-curves-comparison.png)

- **`draw`** (`implicit` in `share/draw/gnuplot.lisp`, from the old
  `implicit_plot.lisp`) samples a 50 × 50 grid (`ip_grid`), samples each
  cell where the sign changes again on a 5 × 5 grid (`ip_grid_in`), and
  places points by linear interpolation. That is the simple loop with a
  finer inner grid. It draws lines down the poles of `tan`, of
  `x*(y - 0.1)/(x - 0.1)` and of `sin(x)/x` at x = 0, and risers on
  `floor`. It also leaves a gap at the 0/0 point, merges the two near
  circles, and its lines stair-step.
- **`plot2d`** (`draw2d-implicit` in `src/plot.lisp`, by Jaime Villate,
  2021) samples a 47 × 47 grid, splits each cell into triangles, and
  refines each crossing with two rounds of bisection and a secant step, so
  its lines are smooth. It rejects a crossing when f at the refined point
  is far from the line between the end values (the ratio must stay under
  1.5). That is a pole test like the endpoint test removed above. It
  handles `tan` cleanly, and `sin(x)/x` because its grid misses x = 0. It
  stops each branch of the rational curves well short of the pole and
  loses the branch through the 0/0 point. It also draws `floor`'s risers,
  merges the near circles, and cuts the parabola tip off at x ≈ 0.45.
- **ax-plots** draws all eight correctly except for the gap left by the
  known limit on the `sin` pole curve.

## Follow-up work

None of this is started. Each item says which limit above it would lift.

- **Interval enclosures to find hidden poles.** Evaluate f over a whole small
  cell with interval arithmetic. A cell that holds a pole gets an unbounded
  enclosure, so it is split, where today its sign changes cancel and the
  branch is lost. This is the "honest plotting" method of Fateman (ISSAC
  1992) and of Tupper's GrafEq (SIGGRAPH 2001). The tracer needs far less
  than IEEE 1788: double floats, bounds widened by an ulp or two instead of
  directed rounding, and real values only. A loose enclosure only costs an
  extra split, so the `X - X` dependency problem matters little here. The
  work is an evaluator over Maxima's expression tree for `+ * / ^`, the
  trig, exp and log functions, `sqrt`, `abs` and `floor`, with anything
  else falling back to today's test. Prior art to read first:
  - Fateman's [ruan.lisp](https://people.eecs.berkeley.edu/~fateman/mma1.6/ruan.lisp)
    (interval arithmetic and plotting in Common Lisp) and
    `interval-struct.lisp` at github.com/rfateman/lisp;
  - the IEEE 1788 engine in Lisp that Stewart Breier described on
    maxima-discuss (threads "interval arithmetic problem -solved" and
    "interval arithmetic, SJB / Claude effort", December 2026), not yet
    published;
  - MPFI, the C interval library on MPFR, which was suggested on the list
    as a reference;
  - SARAG's `intervalArithmetic.mac` in Maxima's share directory, which is
    exact and for polynomials only.

  Quicklisp (dist 2026-01-01) has no interval-arithmetic library:
  `cl-interval` is interval trees, and `computable-reals` does exact reals.
  `float-features` would give portable infinities. Antoniotti, "Why You
  Cannot (Yet) Write an Interval Arithmetic Library in Common Lisp"
  (arXiv 2003.03831), explains why CL itself gives no directed rounding.
- **Symbolic pole exclusion.** Mathematica's `Exclusions` finds where f has
  poles from its form (zeros of denominators, `tan` at odd multiples of
  π/2) and cuts the plot there. A cheaper, partial answer to the same limit:
  it covers poles that `solve` can find, not all of them.
- **Zeros flatter than x^(1/5).** An interval test, or a ratio test whose
  threshold depends on the shape of f near the bracket, would separate them
  from jumps.
- **Features smaller than a small cell.** With enclosures, a cell whose
  enclosure contains 0 can be split even when its corners agree, which
  finds small loops and thin strips.
- **More soak-test families.** Add the probes this review found faults with
  (`sin(x)/x`, the parabola tip, two near circles in both orientations) to
  `numerics-soak/soak_axplots.py`, so a regression shows up there too.
- **Maxima's own plotters.** `draw` and `plot2d` both have faults this
  tracer fixes (see the comparison above), and wxMaxima users get them
  through `wxdraw2d` and `wxplot2d`. Either could reuse the tracer: it
  needs only a way to evaluate f at a point, which both already have.

## Cost

On 100 × 100 grids the probes take 0.1 to 0.3 s each. The slowest, at
0.8 s, is built from `if`, which Maxima evaluates slowly. Most of the time
goes to evaluating f through `ax__value_at`. The extra evaluations
(bisection, sub-cells, centres, splits) happen only in cells the curve
passes through, so the cost grows with the length of the curve, not with
the area of the plot.
