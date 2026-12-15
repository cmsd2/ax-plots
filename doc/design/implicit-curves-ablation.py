"""Ablation study for the implicit-curve tracer: turn off one mechanism at a
time and record what breaks.  doc/design/implicit-curves.md reports the
results and says why each mechanism is kept.

Each variant is a copy of this checkout's ax-plots.mac, ax_plotting.lisp
and rtest_ax-plots.mac with one textual edit.  For each it runs the rtest
suite and traces the probe curves below, measuring, in grid cells:

  off    largest distance from a drawn point to the true curve, |G|/|grad G|
         for an expression G with the same zeros as f and no poles
  chord  the same for the midpoint of each drawn segment
  gap    largest distance from the true curve (contoured by skimage on a
         2001 x 2001 grid of G) to the nearest drawn point
  step   longest segment
  pieces number of polylines, and how many of them are closed

Needs maxima on PATH and numpy, scipy and scikit-image.  Usage:

  python doc/design/implicit-curves-ablation.py OUTDIR [VARIANT ...]
  python doc/design/implicit-curves-ablation.py OUTDIR --table

With no variants it runs them all (each takes about a minute); --table
prints each variant's changes against the baseline from OUTDIR.
"""
import os, re, shutil, subprocess, sys, json, time
import numpy as np
from skimage import measure
from scipy.spatial import cKDTree

SRC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = None  # set from the command line

L = "ax_plotting.lisp"; M = "ax-plots.mac"
VARIANTS = {
  "baseline": [],
  "sub1": [(L, "(defconstant +ax-implicit-sub+ 4)", "(defconstant +ax-implicit-sub+ 1)")],
  "sub2": [(L, "(defconstant +ax-implicit-sub+ 4)", "(defconstant +ax-implicit-sub+ 2)")],
  "sub8": [(L, "(defconstant +ax-implicit-sub+ 4)", "(defconstant +ax-implicit-sub+ 8)")],
  "no-neighbours": [(L, "                 (dotimes (k sub)\n                   (let ((u", "                 (dotimes (k 0)\n                   (let ((u")],
  "linear-interp": [(L, "(defconstant +ax-implicit-bisections+ 8)", "(defconstant +ax-implicit-bisections+ 0)"),
                    (L, "(when (> (+ (abs flo) (abs fhi)) (* 0.6d0 half))", "(when nil")],
  "bisect4": [(L, "(defconstant +ax-implicit-bisections+ 8)", "(defconstant +ax-implicit-bisections+ 4)")],
  "bisect12": [(L, "(defconstant +ax-implicit-bisections+ 8)", "(defconstant +ax-implicit-bisections+ 12)")],
  "no-pole-test": [(L, "(when (> (+ (abs flo) (abs fhi)) (* 0.6d0 half))", "(when nil")],
  "endpoint-test-only": [(L, "(when (> (+ (abs flo) (abs fhi)) (* 0.6d0 half))", "(when (> (+ (abs flo) (abs fhi)) (* 0.5d0 (+ (abs fa) (abs fb))))")],
  "ratio-0.4": [(L, "(* 0.6d0 half))", "(* 0.4d0 half))")],
  "ratio-0.9": [(L, "(* 0.6d0 half))", "(* 0.9d0 half))")],
  "depth0": [(L, "(defconstant +ax-implicit-depth+ 4)", "(defconstant +ax-implicit-depth+ 0)")],
  "depth2": [(L, "(defconstant +ax-implicit-depth+ 4)", "(defconstant +ax-implicit-depth+ 2)")],
  "depth6": [(L, "(defconstant +ax-implicit-depth+ 4)", "(defconstant +ax-implicit-depth+ 6)")],
  "with-mixed-split": [(L, "(case (length sides)\n                       (2 (add-segment",
                         "(if (and (< 0 (count-if #'crossing sides) (length sides)) (< depth +ax-implicit-depth+)) (let ((h (floor len 2))) (dolist (d '((0 . 0) (1 . 0) (0 . 1) (1 . 1))) (march (+ i (* h (car d))) (+ j (* h (cdr d))) h (1+ depth)))) (case (length sides)\n                       (2 (add-segment"),
                        (L, "(progn (add-segment bottom left) (add-segment right top)))))))))",
                         "(progn (add-segment bottom left) (add-segment right top))))))))))")],
  "no-novalue-split": [(L, "(when (and (< 1 (length vals) 4) (< depth +ax-implicit-depth+)", "(when (and nil (< 1 (length vals) 4) (< depth +ax-implicit-depth+)")],
  "saddle-corner-mean": [(L, "(or (f-at (* 0.5d0 (+ (lx i) (lx (+ i len))))\n                                                   (* 0.5d0 (+ (ly j) (ly (+ j len)))))\n                                             (* 0.25d0 (+ v00 v10 v01 v11)))", "(* 0.25d0 (+ v00 v10 v01 v11))")],
  "saddle-split": [(L, "(case (length sides)\n                       (2 (add-segment",
                     "(if (and (= (length sides) 4) (< depth +ax-implicit-depth+)) (let ((h (floor len 2))) (dolist (d '((0 . 0) (1 . 0) (0 . 1) (1 . 1))) (march (+ i (* h (car d))) (+ j (* h (cdr d))) h (1+ depth)))) (case (length sides)\n                       (2 (add-segment"),
                    (L, "(progn (add-segment bottom left) (add-segment right top)))))))))",
                     "(progn (add-segment bottom left) (add-segment right top))))))))))"),
                    (L, "(or (f-at (* 0.5d0 (+ (lx i) (lx (+ i len)))) (* 0.5d0 (+ (ly j) (ly (+ j len))))) (* 0.25d0 (+ v00 v10 v01 v11)))",
                     "(* 0.25d0 (+ v00 v10 v01 v11))")],
  "saddle-always-a": [(L, "(if (eq (pos (or (f-at (* 0.5d0 (+ (lx i) (lx (+ i len))))\n                                                   (* 0.5d0 (+ (ly j) (ly (+ j len)))))\n                                             (* 0.25d0 (+ v00 v10 v01 v11))))\n                                    (pos v00))", "(if t")],
  "saddle-always-b": [(L, "(if (eq (pos (or (f-at (* 0.5d0 (+ (lx i) (lx (+ i len))))\n                                                   (* 0.5d0 (+ (ly j) (ly (+ j len)))))\n                                             (* 0.25d0 (+ v00 v10 v01 v11))))\n                                    (pos v00))", "(if nil")],
  "no-end-join": [(L, "(and (<= (abs (- (car p) (car q))) (* 0.25d0 (abs hx)))", "(and nil (<= (abs (- (car p) (car q))) (* 0.25d0 (abs hx)))")],
  "join-full-step": [(L, "(* 0.25d0 (abs hx))", "(abs hx)"), (L, "(* 0.25d0 (abs hy))", "(abs hy)")],
  "no-numerator": [(M, "  _ax_r: errcatch(rat(_ax_f)),\n", "  return(_ax_f),\n")],
  "rat-denominator": [(M, "  if not ax__divides_by(_ax_f, _ax_xvar, _ax_yvar)\n", "  if freeof(_ax_xvar, _ax_yvar, ratdenom(_ax_r))\n")],
  "always-numerator": [(M, "  if not ax__divides_by(_ax_f, _ax_xvar, _ax_yvar)\n     or not every", "  if not every")],
  "no-ratvar-guard": [(M, "  if not ax__divides_by(_ax_f, _ax_xvar, _ax_yvar)\n     or not every(lambda([_ax_v], _ax_v = _ax_xvar or _ax_v = _ax_yvar\n                                  or freeof(_ax_xvar, _ax_yvar, _ax_v)),\n                  showratvars(_ax_r))\n",
                       "  if not ax__divides_by(_ax_f, _ax_xvar, _ax_yvar)\n")],
}

# name, maxima f (=0), x range, y range, n, numpy G (same zeros, no poles), kind
PROBES = [
 ("rational", "x*(y-0.1)/(x-0.1)+y^2-1", (-2,2), (-2,2), 100, lambda x,y: x*(y-0.1)+(y**2-1)*(x-0.1)),
 ("rational-b", "x*(y-0.7)/(x+0.4)+1.3*y-0.5", (-3,3), (-3,3), 100, lambda x,y: x*(y-0.7)+(1.3*y-0.5)*(x+0.4)),
 ("tight-turn", "x*y-1e-4", (-1,1), (-1,1), 101, lambda x,y: x*y-1e-4),
 ("saddle-cell", "x*y-1e-5", (-1,1.013), (-1,1.007), 100, lambda x,y: x*y-1e-5),
 ("crossing", "x^2-y^2", (-1,1.013), (-1,1.007), 100, lambda x,y: x**2-y**2),
 ("circle", "x^2+y^2-1", (-2,2), (-2,2), 100, lambda x,y: x**2+y**2-1),
 ("small-loop", "(x-0.013)^2+(y+0.007)^2-0.015^2", (-1,1), (-1,1), 100, lambda x,y: (x-0.013)**2+(y+0.007)**2-0.015**2),
 ("tan", "tan(x)-y", (-4,4), (-3,3), 100, lambda x,y: np.sin(x)-y*np.cos(x)),
 ("floor", "floor(x)-y+0.5", (-2,1.99), (-3,3), 100, None),
 ("sloped-jump", "(if x > 0.3 then x+1 else x-1)-y", (-2,2), (-2,2), 100, None),
 ("cube-root", "x^(1/3)-y", (-1,1), (-1,1), 101, lambda x,y: np.cbrt(x)-y),
 ("fifth-root", "x^(1/5)-y", (-1,1), (-1,1), 101, lambda x,y: np.sign(x)*np.abs(x)**0.2-y),
 ("cancelled", "(x^2-y^2)/(x-y)-1", (-2,2), (-2,2), 100, lambda x,y: x+y-1),
 ("cot", "y-1/tan(x)", (-3,3), (-3,3), 100, lambda x,y: y*np.sin(x)-np.cos(x)),
 ("poly10", "(x-1)^10+(y-1)^10-1e-15", (0,2), (0,2), 100, lambda x,y: (x-1)**10+(y-1)**10-1e-15),
 ("hole-sinc", "sin(x)/x-y", (-6,6), (-2,2), 100, lambda x,y: np.sinc(x/np.pi)-y),
 ("parabola-tip", "x-0.005-1000*y^2", (-1,1), (-1,1), 100, lambda x,y: x-0.005-1000*y**2),
 ("tan-tall", "tan(x)-y", (-4,4), (-30,30), 100, lambda x,y: np.sin(x)-y*np.cos(x)),
 ("sin-pole", "x*(y-0.1)/(sin(x)-0.1)+y^2-1", (-2,2), (-2,2), 100, lambda x,y: x*(y-0.1)+(y**2-1)*(np.sin(x)-0.1)),
 ("two-circles-wide", "((x-0.7142)^2+(y-0.7142)^2-1)*((x+0.7142)^2+(y+0.7142)^2-1)", (-2.5,2.513), (-2.5,2.507), 100,
  lambda x,y: ((x-0.7142)**2+(y-0.7142)**2-1)*((x+0.7142)**2+(y+0.7142)**2-1)),
 ("hyperbola-saddle", "(x-0.003)*(y+0.002)-2e-5", (-1,1.013), (-1,1.007), 100, lambda x,y: (x-0.003)*(y+0.002)-2e-5),
 ("two-circles-mirror", "((x-0.70923)^2+(y+0.70923)^2-1)*((x+0.70923)^2+(y-0.70923)^2-1)", (-2.5,2.513), (-2.5,2.507), 100,
  lambda x,y: ((x-0.70923)**2+(y+0.70923)**2-1)*((x+0.70923)**2+(y-0.70923)**2-1)),
 ("line-through-00", "(y-0.1)/(x-0.1)-1", (-2,2), (-2,2), 100, lambda x,y: y-x),
 ("sin-00", "(y-0.1)/(sin(x)-0.1)-1", (-2,2), (-2,2), 100, lambda x,y: y-np.sin(x)),
 ("two-circles", "((x-0.70923)^2+(y-0.70923)^2-1)*((x+0.70923)^2+(y+0.70923)^2-1)", (-2.5,2.513), (-2.5,2.507), 100,
  lambda x,y: ((x-0.70923)**2+(y-0.70923)**2-1)*((x+0.70923)**2+(y+0.70923)**2-1)),
]

def make_variant(name, edits):
    d = os.path.join(OUT, "v", name)
    if os.path.exists(d): shutil.rmtree(d)
    os.makedirs(d)
    for f in ("ax-plots.mac", "ax_plotting.lisp", "rtest_ax-plots.mac"):
        shutil.copy(os.path.join(SRC, f), d)
    for (f, old, new) in edits:
        # match OLD with any run of whitespace where it has one, so the
        # edits survive reindenting
        p = os.path.join(d, f); s = open(p).read()
        pat = re.compile(r"\s+".join(re.escape(w) for w in old.split()))
        hits = pat.findall(s)
        assert len(hits) == 1, (name, old[:60], len(hits))
        open(p, "w").write(pat.sub(lambda m: new, s))
    return d

def maxima(d, body, timeout=1800):
    pre = (f'file_search_maxima: cons("{d}/*.mac", file_search_maxima)$ '
           f'file_search_lisp: cons("{d}/*.lisp", file_search_lisp)$ ')
    r = subprocess.run(["maxima", "--very-quiet", "-r", pre + body + " quit();"], capture_output=True,
                       text=True, stdin=subprocess.DEVNULL, timeout=timeout, cwd=d)
    return r.stdout + r.stderr

def rtest(d):
    out = maxima(d, f'batch("{d}/rtest_ax-plots.mac", test)$')
    m = re.search(r"(\d+)/(\d+) tests passed", out)
    fails = re.search(r"The following \d+ problems? failed: \(([^)]*)\)", out)
    return (m.group(0) if m else "ERROR " + out[-300:]), (fails.group(1) if fails else "")

def probes(d):
    body = 'load("ax-plots")$ linel: 10000000$ '
    for (name, f, xr, yr, n, G) in PROBES:
        body += (f't0: elapsed_real_time()$ c: ax__implicit_curves_2d({f}, x, {xr[0]}, {xr[1]}, y, {yr[0]}, {yr[1]}, {n})$ '
                 f'printf(true, "~%PROBE {name} ~,4f ~a~%", elapsed_real_time()-t0, string(c))$ ')
    out = maxima(d, body)
    res = {}
    for m in re.finditer(r"^PROBE (\S+) (\S+) (.*)$", out, re.M):
        txt = m.group(3).replace("false", "None")
        try: c = eval(txt)
        except Exception: c = None
        res[m.group(1)] = (float(m.group(2)), c)
    return res, out

def pieces(c):
    ps, cur = [], []
    for u, v in zip(*c):
        if u is None: ps.append(cur); cur = []
        else: cur.append((u, v))
    ps.append(cur)
    return [np.array(p) for p in ps if len(p)]

def metrics(probe, c):
    name, f, xr, yr, n, G = probe
    cell = (xr[1]-xr[0])/(n-1)
    ps = pieces(c)
    out = {"pieces": len(ps), "closed": sum(1 for p in ps if len(p) > 2 and np.allclose(p[0], p[-1]))}
    if not ps: return out
    P = np.vstack(ps)
    out["step"] = max((np.hypot(*np.diff(p, axis=0).T).max() if len(p) > 1 else 0) for p in ps) / cell
    out["minabs"] = float(np.min(np.abs(P[:,0]) + np.abs(P[:,1])))
    if G is None: return out
    def dist(Q):
        x, y = Q[:,0], Q[:,1]; h = 1e-7
        g = G(x, y); gx = (G(x+h, y)-G(x-h, y))/(2*h); gy = (G(x, y+h)-G(x, y-h))/(2*h)
        return np.abs(g)/np.maximum(np.hypot(gx, gy), 1e-300)/cell
    with np.errstate(all="ignore"):
        out["off"] = float(np.nanmax(dist(P)))
        mids = np.vstack([(p[1:]+p[:-1])/2 for p in ps if len(p) > 1]) if any(len(p) > 1 for p in ps) else P
        out["chord"] = float(np.nanmax(dist(mids)))
        N = 2001
        xs = np.linspace(*xr, N); ys = np.linspace(*yr, N)
        X, Y = np.meshgrid(xs, ys)
        Z = G(X, Y)
        Z = np.where(np.isfinite(Z), Z, np.nan)
        ref = [np.column_stack([xs[0]+cc[:,1]*(xs[-1]-xs[0])/(N-1), ys[0]+cc[:,0]*(ys[-1]-ys[0])/(N-1)])
               for cc in measure.find_contours(Z, 0.0)]
        if ref:
            R = np.vstack(ref)
            # leave out where the reference itself is unresolved (|grad| tiny)
            dd, _ = cKDTree(P).query(R)
            out["gap"] = float(dd.max()/cell)
    return out

def table():
    base = json.load(open(os.path.join(OUT, "res-baseline.json")))["probes"]
    def r(v): return round(v, 3) if isinstance(v, float) else v
    print("baseline")
    for k, m in base.items():
        print("  ", k, {a: r(b) for a, b in m.items()})
    for name in VARIANTS:
        f = os.path.join(OUT, f"res-{name}.json")
        if name == "baseline" or not os.path.exists(f): continue
        row = json.load(open(f))
        t = sum(m.get("t", 0) for m in row["probes"].values())
        tb = sum(m.get("t", 0) for m in base.values())
        print(f"== {name}: {row['rtest']}, failed {row['fails'] or 'none'}; time {t:.2f} s vs {tb:.2f} s")
        for k, m in row["probes"].items():
            b = base[k]; diffs = []
            for key in ("pieces", "closed", "off", "chord", "gap", "step"):
                x, y = m.get(key), b.get(key)
                if x is None or y is None:
                    if x != y: diffs.append(f"{key} {r(y)} -> {r(x)}")
                elif isinstance(x, int) and x != y: diffs.append(f"{key} {y} -> {x}")
                elif isinstance(x, float) and abs(x - y) > 0.02 + 0.2 * abs(y):
                    diffs.append(f"{key} {r(y)} -> {r(x)}")
            if "error" in m: diffs.append("no result")
            if diffs: print("    ", k + ":", "; ".join(diffs))

if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1])
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[2:] == ["--table"]:
        table(); sys.exit()
    names = sys.argv[2:] or list(VARIANTS)
    for name in names:
        d = make_variant(name, VARIANTS[name])
        rt, fails = rtest(d)
        res, raw = probes(d)
        row = {"variant": name, "rtest": rt, "fails": fails, "probes": {}}
        for p in PROBES:
            if p[0] in res and res[p[0]][1] is not None:
                t, c = res[p[0]]
                m = metrics(p, c); m["t"] = t
                row["probes"][p[0]] = m
            else:
                row["probes"][p[0]] = {"error": True}
        json.dump(row, open(os.path.join(OUT, f"res-{name}.json"), "w"), indent=1)
        if not res: open(os.path.join(OUT, f"raw-{name}.txt"), "w").write(raw)
        print(name, rt, "failed:", fails or "none", flush=True)
