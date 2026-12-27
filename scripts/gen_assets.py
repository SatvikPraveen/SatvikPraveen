#!/usr/bin/env python3
"""Generate the profile README SVG assets in dark and light variants.

Usage:  python3 scripts/gen_assets.py            # writes into Assets/
        python3 scripts/gen_assets.py <dir>      # writes into <dir>

The SVGs use only inline CSS and system fonts, so they render inside
GitHub's image proxy. Each graphic has a -dark and -light variant that
README.md selects with <picture> / prefers-color-scheme.
"""
import math, os, random, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "Assets")
os.makedirs(OUT, exist_ok=True)

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES = {
    "dark": dict(bg="#0d1117", bg2="#111827", panel="#161b22", panel2="#1c2230", border="#30363d",
                 text="#e6edf3", muted="#8b949e", faint="#21262d",
                 a1="#2dd4bf", a2="#818cf8", a3="#38bdf8", glow="#2dd4bf"),
    "light": dict(bg="#ffffff", bg2="#f3f6fb", panel="#f6f8fa", panel2="#eef2f7", border="#d0d7de",
                  text="#1f2328", muted="#57606a", faint="#eaeef2",
                  a1="#0d9488", a2="#4f46e5", a3="#0369a1", glow="#0d9488"),
}

def write(name, theme, body):
    path = os.path.join(OUT, f"{name}-{theme}.svg")
    with open(path, "w") as f:
        f.write(body)
    print("wrote", path)

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# ---------------------------------------------------------------- banner
# A contour terrain with a layered, triangulated graph draped over it.
# Left to right: an image grid breaks into noise, which resolves into
# structure. A dotted trail shows gradient descent into a valley, and the
# mesh is pruned towards the right while the surface stays intact.
BANNER = {
    "dark": dict(bg="#0d1117", bg2="#111827", border="#30363d", text="#e6edf3", muted="#8b949e",
                 a1="#2dd4bf", a2="#818cf8", a3="#38bdf8", warm="#fbbf24", core="#fff7e0", gd="#f472b6",
                 line=.62, far=.30),
    "light": dict(bg="#ffffff", bg2="#f3f6fb", border="#d0d7de", text="#1f2328", muted="#57606a",
                  a1="#0d9488", a2="#4f46e5", a3="#0369a1", warm="#d97706", core="#fff7e0", gd="#db2777",
                  line=.70, far=.38),
}

W, H = 1200, 300
X0, XS = 430, 800          # u in [0,1] -> x
Y0, DV, HS = 114, 186, 138  # v in [0,1] (back -> front), height scale
UN = 0.27                  # left of this the terrain dissolves into noise

# (u, v, amplitude, sigma_u, sigma_v)
PEAKS = [(0.335, 0.50, 0.52, 0.056, 0.17),
         (0.525, 0.42, 1.00, 0.074, 0.20),
         (0.775, 0.52, 0.68, 0.062, 0.17),
         (0.940, 0.40, 0.46, 0.046, 0.15)]


def height(u, v):
    h = 0.06
    for pu, pv, a, su, sv in PEAKS:
        h += a * math.exp(-((u - pu) ** 2 / (2 * su * su) + (v - pv) ** 2 / (2 * sv * sv)))
    h += 0.050 * math.sin(9 * u + 3 * v) + 0.040 * math.sin(17 * u - 7 * v + 1.3)
    h += 0.030 * math.sin(30 * v + 4 * u) + 0.022 * math.sin(41 * u + 13 * v + 0.7)
    return h


def proj(u, v, h):
    return X0 + XS * u, Y0 + DV * v - HS * h


def f1(x):
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


# ------------------------------------------------------------ contours
NU, NV = 168, 60
GRID = [[height(i / NU, j / NV) for i in range(NU + 1)] for j in range(NV + 1)]
LEVELS = [round(-0.03 + 0.026 * k, 3) for k in range(9)] + [round(0.21 + 0.031 * k, 3) for k in range(30)]


def contour(level):
    """Marching squares -> list of polylines of (u, v); closed ones repeat the first point."""
    pts, adj = {}, {}

    def cross(key, ua, va, ha, ub, vb, hb):
        if key not in pts:
            t = (level - ha) / (hb - ha)
            pts[key] = (ua + (ub - ua) * t, va + (vb - va) * t)
        return key

    for j in range(NV):
        for i in range(NU):
            a, b = GRID[j][i], GRID[j][i + 1]
            c, d = GRID[j + 1][i + 1], GRID[j + 1][i]
            u0, u1, v0, v1 = i / NU, (i + 1) / NU, j / NV, (j + 1) / NV
            ks = []
            if (a > level) != (b > level): ks.append(cross(("h", i, j), u0, v0, a, u1, v0, b))
            if (b > level) != (c > level): ks.append(cross(("v", i + 1, j), u1, v0, b, u1, v1, c))
            if (c > level) != (d > level): ks.append(cross(("h", i, j + 1), u1, v1, c, u0, v1, d))
            if (d > level) != (a > level): ks.append(cross(("v", i, j), u0, v1, d, u0, v0, a))
            for k in range(0, len(ks) - 1, 2):
                adj.setdefault(ks[k], []).append(ks[k + 1])
                adj.setdefault(ks[k + 1], []).append(ks[k])
    lines, seen = [], set()

    def walk(start):
        chain, prev, cur = [start], None, start
        seen.add(start)
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt:
                if len(adj[cur]) == 2 and start in adj[cur] and len(chain) > 2:
                    chain.append(start)
                break
            prev, cur = cur, nxt[0]
            seen.add(cur)
            chain.append(cur)
        return [pts[k] for k in chain]

    for k in adj:
        if k not in seen and len(adj[k]) == 1:
            lines.append(walk(k))
    for k in adj:
        if k not in seen:
            lines.append(walk(k))
    return [l for l in lines if len(l) > 3]


def delaunay(P):
    """Bowyer-Watson; returns a set of index pairs."""
    def circ(a, b, c):
        ax, ay = P[a]; bx, by = P[b]; cx, cy = P[c]
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-9:
            return (0, 0, float("inf"))
        ux = ((ax*ax + ay*ay) * (by - cy) + (bx*bx + by*by) * (cy - ay) + (cx*cx + cy*cy) * (ay - by)) / d
        uy = ((ax*ax + ay*ay) * (cx - bx) + (bx*bx + by*by) * (ax - cx) + (cx*cx + cy*cy) * (bx - ax)) / d
        return (ux, uy, (ux - ax) ** 2 + (uy - ay) ** 2)
    n = len(P)
    P = list(P) + [(-5000, -5000), (7000, -5000), (600, 9000)]
    tris = {(n, n + 1, n + 2): circ(n, n + 1, n + 2)}
    for i in range(n):
        x, y = P[i]
        bad = [t for t, (ux, uy, r2) in tris.items() if (x - ux) ** 2 + (y - uy) ** 2 < r2]
        cnt = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2])):
                e = (min(e), max(e)); cnt[e] = cnt.get(e, 0) + 1
            del tris[t]
        for (a, b), k in cnt.items():
            if k == 1:
                t = tuple(sorted((a, b, i))); tris[t] = circ(*t)
    E = set()
    for a, b, c in tris:
        for e in ((a, b), (b, c), (a, c)):
            if e[0] < n and e[1] < n:
                E.add((min(e), max(e)))
    return E


def build(theme):
    c = BANNER[theme]
    rnd = random.Random(11)
    out = []

    # ---- distant ranges (parallax) and sky particles
    for k, (base, amp, op) in enumerate(((70, 26, .10), (88, 20, .16))):
        d = [f"M{X0} {H}"]
        for i in range(0, 97):
            u = i / 96
            y = base - amp * (0.55 * math.sin(7.3 * u + 1.7 * k) + 0.3 * math.sin(15.1 * u + 0.6 + k) + 0.15 * math.sin(33 * u + 2.1 * k)) + 24 * (1 - u)
            d.append(f"L{f1(X0 + XS * u)} {f1(y)}")
        d.append(f"L{W} {H}Z")
        out.append(f'<path d="{"".join(d)}" fill="url(#sweep)" fill-opacity="{op * 0.45:.3f}" stroke="url(#sweep)" stroke-opacity="{op * 2.2:.2f}" stroke-width=".8"/>')
    sky = []
    for k in range(90):
        x, y = X0 + 60 + rnd.random() * (XS - 70), 6 + rnd.random() ** 1.5 * 110
        tw = f' class="tw d{k % 6}"' if k % 3 == 0 else ""
        sky.append(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{f1(0.5 + rnd.random() * 0.9)}"{tw}/>')
    out.append(f'<g class="sky">{"".join(sky)}</g>')

    # ---- wireframe: lines of constant depth across the surface
    wf = []
    for j in range(1, 34):
        v = j / 34
        d, pen = [], False
        for i in range(0, 141):
            u = i / 140
            if u < UN * 0.9:
                continue
            x, y = proj(u, v, height(u, v))
            d.append(("L" if pen else "M") + f"{f1(x)} {f1(y)}"); pen = True
        wf.append(f'<path d="{"".join(d)}" stroke-opacity="{0.10 + 0.20 * v:.2f}"/>')
    out.append(f'<g fill="none" stroke="url(#sweep)" stroke-width=".6">{"".join(wf)}</g>')

    # ---- terrain: clean contours on the right, noise particles on the left
    line_paths, dot_d, loops = [], [], {}
    for li, lv in enumerate(LEVELS):
        d = []
        for poly in contour(lv):
            closed = poly[0] == poly[-1]
            if closed:
                loops.setdefault(lv, []).append(poly)
            pen = False
            for n, (u, v) in enumerate(poly):
                x, y = proj(u, v, lv)
                if u < UN:
                    k = (1 - u / UN) ** 1.4
                    if n % 2 == 0 and rnd.random() < 0.85:
                        jx, jy = rnd.gauss(0, 20 * k + 0.6), rnd.gauss(0, 15 * k + 0.6)
                        dot_d.append(f"M{f1(x + jx)} {f1(y + jy)}h0")
                    if u < UN * 0.82:
                        pen = False
                        continue
                if n % 2 and 0 < n < len(poly) - 1 and pen:
                    continue  # thin the polyline: every other vertex is enough
                d.append(("L" if pen else "M") + f"{f1(x)} {f1(y)}")
                pen = True
        if d:
            rel = li / (len(LEVELS) - 1)
            op = c["far"] + (c["line"] - c["far"]) * rel
            sw = 0.7 + 0.45 * rel
            line_paths.append(f'<path d="{"".join(d)}" stroke-opacity="{op:.2f}" stroke-width="{sw:.2f}"/>')
    # loose noise further left (the "pure noise" end of the strip)
    for _ in range(520):
        u = rnd.random() ** 1.6 * UN
        v = rnd.random()
        x, y = proj(u, v, height(u, v))
        k = (1 - u / UN)
        dot_d.append(f"M{f1(x + rnd.gauss(0, 26 * k + 2))} {f1(y + rnd.gauss(0, 30 * k + 2))}h0")
    out.append(f'<g fill="none" stroke="url(#sweep)" stroke-linejoin="round">{"".join(line_paths)}</g>')
    out.append(f'<path d="{"".join(dot_d)}" class="grain"/>')

    # ---- highlighted ring on each main peak
    rings, ring_d = [], []
    for pu, pv, a, su, sv in PEAKS:
        target = 0.06 + a * (0.60 if a > 0.6 else 0.50)
        best = None
        for lv in sorted((l for l in LEVELS if l in loops), key=lambda l: abs(l - target)):
            cand = [p for p in loops[lv]
                    if max(q[0] for q in p) - min(q[0] for q in p) < 3.4 * su
                    and min(q[0] for q in p) < pu < max(q[0] for q in p)
                    and min(q[1] for q in p) < pv < max(q[1] for q in p)]
            if cand:
                best = max(cand, key=len)
                break
        if best is None:
            continue
        d = "".join(("M" if n == 0 else "L") + "%s %s" % tuple(map(f1, proj(u, v, lv))) for n, (u, v) in enumerate(best)) + "Z"
        rings.append(f'<path d="{d}"/>')
        pp = [proj(u, v, lv) for u, v in best]
        ring_d.append((d, sum(math.dist(pp[i], pp[i - 1]) for i in range(len(pp)))))
    out.append(f'<g class="ring" filter="url(#bloom)" opacity=".7">{"".join(rings)}</g>')
    out.append(f'<g class="ring">{"".join(rings)}</g>')
    ring_css = []
    for k, (d, L) in enumerate(ring_d):  # a slow highlight running once around each ring
        out.append(f'<path d="{d}" class="rglow r{k}" stroke-dasharray="{L * .08:.1f} {L * .92:.1f}"/>'
                   f'<path d="{d}" class="rspark r{k}" stroke-dasharray="{L * .05:.1f} {L * .95:.1f}"/>')
        ring_css.append(f".r{k} {{ animation-name: around{k}; }} @keyframes around{k} {{ to {{ stroke-dashoffset: -{L:.1f} }} }}")
    ring_css = "\n    ".join(ring_css)

    # ---- layered graph draped over the terrain
    nodes = []
    tries = 0
    while len(nodes) < 270 and tries < 60000:
        tries += 1
        u, v = 0.13 + rnd.random() * 0.86, 0.02 + rnd.random() * 0.96
        h = height(u, v)
        x, y = proj(u, v, h)
        if y < 10 or y > H - 8 or x > W - 8:
            continue
        if any((x - n[0]) ** 2 + (y - n[1]) ** 2 < 21.5 ** 2 for n in nodes):
            continue
        layer = 0 if v < 0.34 else 1 if v < 0.68 else 2
        nodes.append((x, y, layer, u))
    edges = set()
    for a, b in delaunay([(n[0], n[1]) for n in nodes]):
        if (nodes[a][0] - nodes[b][0]) ** 2 + (nodes[a][1] - nodes[b][1]) ** 2 < 74 ** 2:
            edges.add((a, b))
    edges = sorted(edges)
    rp = random.Random(5)
    pruned = []
    for a, b in edges:
        t = max(0.0, min(1.0, ((nodes[a][3] + nodes[b][3]) / 2 - 0.66) / 0.20))
        if rp.random() < 0.80 * t * t * (3 - 2 * t):
            pruned.append((a, b))
    edges = [e for e in edges if e not in set(pruned)]
    alive = {i for e in edges for i in e}
    out.append('<path d="%s" class="pruned"/>' % "".join(
        f"M{f1(nodes[a][0])} {f1(nodes[a][1])}L{f1(nodes[b][0])} {f1(nodes[b][1])}" for a, b in pruned))
    by_layer = {0: [], 1: [], 2: []}
    for a, b in edges:
        l = min(nodes[a][2], nodes[b][2])
        by_layer[l].append(f"M{f1(nodes[a][0])} {f1(nodes[a][1])}L{f1(nodes[b][0])} {f1(nodes[b][1])}")
    for l, cls in ((0, "e0"), (1, "e1"), (2, "e2")):
        out.append(f'<path d="{"".join(by_layer[l])}" class="edge {cls}"/>')
    # pulses travelling along a few edges
    pulse = [e for e in edges if min(nodes[e[0]][2], nodes[e[1]][2]) >= 1 and nodes[e[0]][3] > 0.3]
    rnd.shuffle(pulse)
    for k, (a, b) in enumerate(pulse[:22]):
        out.append(f'<line x1="{f1(nodes[a][0])}" y1="{f1(nodes[a][1])}" x2="{f1(nodes[b][0])}" y2="{f1(nodes[b][1])}" class="pulse d{k % 6}"/>')
    circ = {0: [], 1: [], 2: []}
    dead = []
    for k, (x, y, l, u) in enumerate(nodes):
        r = (1.3, 2.1, 3.4)[l] + (0.9 if k % 7 == 0 else 0)
        tw = f' class="d{(k * 7) % 10}"'
        if k not in alive:
            dead.append(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{f1(r * 0.8)}"/>')
            continue
        circ[l].append(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{f1(r)}"{tw}/>')
    for l in (0, 1, 2):
        out.append(f'<g class="n{l}">{"".join(circ[l])}</g>')

    out.append(f'<g class="dead">{"".join(dead)}</g>')

    # ---- gradient descent: a trail stepping downhill into the valley
    gu, gv, lr, trail = 0.568, 0.47, 0.0026, []
    for _ in range(80):
        trail.append((gu, gv))
        e = 1e-4
        du = (height(gu + e, gv) - height(gu - e, gv)) / (2 * e)
        dv = (height(gu, gv + e) - height(gu, gv - e)) / (2 * e)
        su_, sv_ = lr * du, lr * dv * 3.0
        if (su_ * su_ + sv_ * sv_) ** 0.5 < 0.0009 or len(trail) >= 44:
            break
        gu, gv = gu - su_, min(0.97, max(0.03, gv - sv_))
    tp = [proj(u, v, height(u, v)) for u, v in trail]
    td = "".join(("M" if n == 0 else "L") + f"{f1(x)} {f1(y - 2)}" for n, (x, y) in enumerate(tp))
    tl = sum(math.dist(tp[i], tp[i - 1]) for i in range(1, len(tp)))
    out.append(f'<path d="{td}" class="gdline"/>')
    out.append('<g class="gdstep">' + "".join(
        f'<circle cx="{f1(x)}" cy="{f1(y - 2)}" r="{f1(max(1.2, 3.1 - 0.07 * n))}"/>' for n, (x, y) in enumerate(tp)) + '</g>')
    (sx, sy), (ex, ey) = tp[0], tp[-1]
    out.append(f'<circle cx="{f1(sx)}" cy="{f1(sy - 2)}" r="5.5" class="gdstart"/>')
    out.append(f'<g transform="translate({f1(ex)} {f1(ey - 2)})" class="gdend"><circle r="7"/><circle r="3.4"/><path d="M-10 0h5M5 0h5M0 -10v5M0 5v5"/></g>')
    out.append(f'<path d="{td}" class="gdball" stroke-dasharray="0.1 {tl + 40:.1f}"/>')
    gd_css = f"@keyframes gdrun {{ 0% {{ stroke-dashoffset: 0; opacity: 0 }} 6% {{ opacity: 1 }} 70% {{ stroke-dashoffset: -{tl:.1f}; opacity: 1 }} 82%,100% {{ stroke-dashoffset: -{tl:.1f}; opacity: 0 }} }}"

    # ---- hubs on the peaks, joined by arcs
    hubs = [proj(0.105, 0.30, height(0.105, 0.30))]
    for pu, pv, a, su, sv in PEAKS:
        x, y = proj(pu, pv, height(pu, pv))
        hubs.append((x, y - 3))
    arcs = []
    for (x1, y1), (x2, y2) in zip(hubs, hubs[1:]):
        cy = max(8, min(y1, y2) - 0.26 * (x2 - x1))
        arcs.append(f"M{f1(x1)} {f1(y1)}Q{f1((x1 + x2) / 2)} {f1(cy)} {f1(x2)} {f1(y2)}")
    x1, y1 = hubs[2]; x2, y2 = hubs[4]
    arcs.append(f"M{f1(x1)} {f1(y1)}Q{f1((x1 + x2) / 2)} -22 {f1(x2)} {f1(y2)}")
    x1, y1 = hubs[0]; x2, y2 = hubs[2]
    arcs.append(f"M{f1(x1)} {f1(y1)}Q{f1((x1 + x2) / 2 - 40)} -30 {f1(x2)} {f1(y2)}")
    out.append(f'<path d="{"".join(arcs)}" class="arc" filter="url(#bloom)" opacity=".8"/>')
    out.append(f'<path d="{"".join(arcs)}" class="arc"/>')
    mx, my = hubs[2]
    out.append(f'<g transform="translate({f1(mx)} {f1(my)})" class="orbit"><ellipse rx="30" ry="9"/><ellipse rx="46" ry="14" class="o2"/><ellipse rx="64" ry="19" class="o3"/></g>')
    drops = "".join(f"M{f1(x)} {f1(y + 8)}V{f1(min(H - 6, y + 46 + 10 * (k % 3)))}" for k, (x, y) in enumerate(hubs[1:]))
    out.append(f'<path d="{drops}" class="drop"/>')
    for k, a in enumerate(arcs):
        out.append(f'<path d="{a}" class="spark d{k % 6}"/>')
    for k, (x, y) in enumerate(hubs):
        out.append(f'<g transform="translate({f1(x)} {f1(y)})"><circle r="20" fill="url(#hubglow)" class="tw d{k}"/>'
                   f'<circle r="7.5" class="hring"/><circle r="3.2" class="hcore"/></g>')

    # ---- pixel grid (the "image") dissolving into the particle field
    gx, gy, cell, gap, n = 516, 22, 8.5, 2, 8
    px = []
    for j in range(n):
        for i in range(n):
            val = math.exp(-(((i - 2.6) ** 2 + (j - 4.4) ** 2) / 7.0)) + 0.85 * math.exp(-(((i - 5.4) ** 2 + (j - 2.2) ** 2) / 4.0))
            val = min(1, 0.10 + val) * (0.75 + 0.25 * rnd.random())
            px.append(f'<rect x="{f1(gx + i * (cell + gap))}" y="{f1(gy + j * (cell + gap))}" width="{cell}" height="{cell}" rx="1.5" fill-opacity="{val:.2f}"{' class="tw d%d"' % ((i * 3 + j * 5) % 10) if (i * 7 + j * 3) % 4 == 0 else ''}/>')
    span = n * (cell + gap)
    for pk in range(70):  # cells breaking away to the right and downwards
        t = rnd.random() ** 0.8
        x = gx + span + 4 + t * 120 + rnd.gauss(0, 5)
        y = gy + rnd.random() * span + t * 46 + rnd.gauss(0, 9 * t)
        s = cell * (1 - 0.72 * t)
        px.append(f'<rect x="{f1(x)}" y="{f1(y)}" width="{f1(s)}" height="{f1(s)}" rx="{f1(1.5 + 2.5 * t)}" fill-opacity="{0.75 * (1 - t) + 0.12:.2f}" class="{('pa', 'pb', 'pc')[pk % 3]} d{(pk * 3) % 10}"/>')
    out.append(f'<g fill="url(#sweep)">{"".join(px)}</g>')
    out.append(f'<rect x="{gx - 5}" y="{gy - 5}" width="{f1(span + 8)}" height="{f1(span + 8)}" rx="6" class="frame"/>')
    out.append(f'<rect x="{gx - 3}" y="{gy - 3}" width="{f1(span + 4)}" height="2" rx="1" class="scan"/>')
    cm = "".join(f"M{gx - 5 + dx} {gy - 5 + dy}h{sx * 9}M{gx - 5 + dx} {gy - 5 + dy}v{sy * 9}" for dx, dy, sx, sy in ((-4, -4, 1, 1), (span + 12, -4, -1, 1), (-4, span + 12, 1, -1), (span + 12, span + 12, -1, -1)))
    out.append(f'<path d="{cm}" class="corner"/>')

    art = "\n".join(out)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">Satvik Praveen</title>
<desc id="desc">PhD Researcher at USF: computer vision, generative AI and efficient ML</desc>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{c['bg']}"/><stop offset="1" stop-color="{c['bg2']}"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{c['a1']}"/><stop offset="0.55" stop-color="{c['a3']}"/><stop offset="1" stop-color="{c['a2']}"/>
  </linearGradient>
  <linearGradient id="sweep" gradientUnits="userSpaceOnUse" x1="{X0}" y1="0" x2="{W}" y2="0">
    <stop offset="0" stop-color="{c['a1']}"/><stop offset="0.55" stop-color="{c['a3']}"/><stop offset="1" stop-color="{c['a2']}"/>
  </linearGradient>
  <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{c['a2']}" stop-opacity="0.24"/><stop offset="1" stop-color="{c['a2']}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="halo2" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{c['a1']}" stop-opacity="0.13"/><stop offset="1" stop-color="{c['a1']}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="hubglow" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{c['warm']}" stop-opacity="0.55"/><stop offset="1" stop-color="{c['warm']}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="fadeL" gradientUnits="userSpaceOnUse" x1="{X0}" y1="0" x2="{X0 + 150}" y2="0">
    <stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/>
  </linearGradient>
  <filter id="bloom" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="4.5"/></filter>
  <filter id="soft" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="13"/></filter>
  <mask id="artmask" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
    <rect width="{W}" height="{H}" fill="url(#fadeL)"/>
    <g filter="url(#soft)" fill="#000">
      <rect x="20" y="168" width="810" height="38" fill-opacity=".95"/>
      <rect x="20" y="206" width="850" height="34" fill-opacity=".95"/>
      <rect x="20" y="84" width="470" height="60" fill-opacity=".93"/>
    </g>
  </mask>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
    <circle cx="1.5" cy="1.5" r="1.2" fill="{c['border']}"/>
  </pattern>
  <clipPath id="clip"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  <style>
    .name {{ font: 700 54px {FONT}; fill: {c['text']}; letter-spacing: -0.5px; }}
    .tag  {{ font: 500 21px {FONT}; fill: {c['text']}; opacity: .92; }}
    .sub  {{ font: 400 15.5px {FONT}; fill: {c['muted']}; }}
    .grain {{ fill: none; stroke: url(#sweep); stroke-width: 1.5; stroke-linecap: round; stroke-opacity: .6; }}
    .ring {{ fill: {c['warm']}; fill-opacity: .05; stroke: {c['warm']}; stroke-width: 2; stroke-linejoin: round; stroke-opacity: .95; animation: ringPulse 10s ease-in-out infinite; }}
    .edge {{ fill: none; stroke: url(#sweep); }}
    .e0 {{ stroke-width: .7; stroke-opacity: .28; }}
    .e1 {{ stroke-width: 1; stroke-opacity: .45; }}
    .e2 {{ stroke-width: 1.3; stroke-opacity: .65; }}
    .n0 {{ fill: {c['a3']}; fill-opacity: .45; }}
    .n1 {{ fill: {c['a1']}; fill-opacity: .8; }}
    .n2 {{ fill: {c['a1']}; stroke: {c['bg']}; stroke-width: 1.6; }}
    .tw {{ animation: twinkle 8s ease-in-out infinite; }}
    .n0 circle, .n1 circle, .n2 circle {{ transform-box: fill-box; transform-origin: center; animation-name: breathe; animation-duration: 7.5s; animation-timing-function: ease-in-out; animation-iteration-count: infinite; }}
    .n0 circle {{ animation-duration: 10s; }}
    .pulse {{ stroke: {c['core']}; stroke-width: 1.6; stroke-linecap: round; stroke-dasharray: 7 160; stroke-dashoffset: 7; stroke-opacity: .9; animation: travel 7.5s linear infinite; }}
    .arc {{ fill: none; stroke: {c['warm']}; stroke-width: 1.3; stroke-opacity: .7; }}
    .spark {{ fill: none; stroke: {c['core']}; stroke-width: 2.2; stroke-linecap: round; stroke-dasharray: 16 900; stroke-dashoffset: 16; animation: arcTravel 12s linear infinite; }}
    .hring {{ fill: {c['bg']}; fill-opacity: .55; stroke: {c['warm']}; stroke-width: 1.8; }}
    .hcore {{ fill: {c['core']}; }}
    .frame {{ fill: none; stroke: {c['a1']}; stroke-opacity: .45; stroke-dasharray: 3 4; }}
    .pa, .pb, .pc {{ transform-box: fill-box; transform-origin: center; animation-duration: 12s; animation-timing-function: ease-in-out; animation-iteration-count: infinite; }}
    .pa {{ animation-name: driftA; }} .pb {{ animation-name: driftB; animation-duration: 15s; }} .pc {{ animation-name: driftC; animation-duration: 10.5s; }}
    .rspark, .rglow {{ fill: none; stroke: {c['core']}; stroke-linecap: round; stroke-dashoffset: 0; animation: around0 18s linear infinite; }}
    .rspark {{ stroke-width: 2.4; stroke-opacity: .95; }}
    .rglow {{ stroke-width: 6; stroke-opacity: .28; }}
    {ring_css}
    .r1 {{ animation-duration: 21s; animation-delay: -6s; }} .r2 {{ animation-duration: 17s; animation-delay: -11s; }} .r3 {{ animation-duration: 19.5s; animation-delay: -15s; }}
    .pruned {{ fill: none; stroke: {c['muted']}; stroke-width: .7; stroke-opacity: .5; stroke-dasharray: 1.5 4; }}
    .dead {{ fill: none; stroke: {c['muted']}; stroke-width: 1; stroke-opacity: .55; }}
    .gdline {{ fill: none; stroke: {c['core']}; stroke-width: 1.2; stroke-opacity: .75; stroke-dasharray: 2 3.5; stroke-linejoin: round; }}
    .gdstep {{ fill: {c['gd']}; stroke: {c['bg']}; stroke-width: .8; }}
    .gdstart {{ fill: none; stroke: {c['gd']}; stroke-width: 1.6; }}
    .gdend {{ fill: none; stroke: {c['gd']}; stroke-width: 1.5; }}
    .gdball {{ fill: none; stroke: {c['gd']}; stroke-width: 7; stroke-linecap: round; animation: gdrun 16s ease-out infinite; }}
    {gd_css}
    .sky {{ fill: {c['a3']}; fill-opacity: .55; }}
    .orbit {{ fill: none; stroke: {c['warm']}; stroke-width: 1; stroke-opacity: .7; stroke-dasharray: 2 5; animation: spin 34s linear infinite; }}
    .orbit .o2 {{ stroke-opacity: .45; stroke-dasharray: 1 6; }}
    .orbit .o3 {{ stroke-opacity: .28; stroke-dasharray: 1 9; }}
    .drop {{ fill: none; stroke: {c['warm']}; stroke-width: 1; stroke-opacity: .5; stroke-dasharray: 2 4; }}
    .scan {{ fill: {c['core']}; fill-opacity: .75; animation: scan 12s ease-in-out infinite; }}
    .corner {{ fill: none; stroke: {c['a1']}; stroke-width: 1.4; stroke-opacity: .9; }}
    .d1 {{ animation-delay: -1.4s }} .d2 {{ animation-delay: -3s }} .d3 {{ animation-delay: -4.4s }}
    .d4 {{ animation-delay: -5.8s }} .d5 {{ animation-delay: -7.1s }}
    .d6 {{ animation-delay: -0.7s }} .d7 {{ animation-delay: -2.3s }} .d8 {{ animation-delay: -3.7s }} .d9 {{ animation-delay: -5.1s }}
    @keyframes spin {{ to {{ stroke-dashoffset: -140 }} }}
    @keyframes scan {{ 0%,100% {{ transform: translateY(0) }} 50% {{ transform: translateY(84px) }} }}
    @keyframes driftA {{ 0% {{ transform: translate(-9px,-4px) rotate(0deg) scale(1.1); opacity: 0 }} 25% {{ opacity: 1 }} 70% {{ opacity: .9 }} 100% {{ transform: translate(16px,9px) rotate(50deg) scale(.55); opacity: 0 }} }}
    @keyframes driftB {{ 0% {{ transform: translate(-6px,3px) rotate(0deg) scale(1); opacity: 0 }} 30% {{ opacity: 1 }} 100% {{ transform: translate(20px,-5px) rotate(-40deg) scale(.6); opacity: 0 }} }}
    @keyframes driftC {{ 0%,100% {{ transform: translate(0,0) scale(1); opacity: .95 }} 50% {{ transform: translate(7px,6px) scale(.65); opacity: .35 }} }}
    @keyframes breathe {{ 0%,100% {{ transform: scale(1); opacity: 1 }} 50% {{ transform: scale(.5); opacity: .6 }} }}
    @keyframes twinkle {{ 0%,100% {{ opacity: .55 }} 50% {{ opacity: 1 }} }}
    @keyframes ringPulse {{ 0%,100% {{ stroke-opacity: .75 }} 50% {{ stroke-opacity: 1 }} }}
    @keyframes travel {{ to {{ stroke-dashoffset: -160 }} }}
    @keyframes arcTravel {{ to {{ stroke-dashoffset: -900 }} }}
  </style>
</defs>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <rect width="{W}" height="{H}" fill="url(#dots)" opacity=".55"/>
  <circle cx="1010" cy="150" r="250" fill="url(#halo)"/>
  <circle cx="700" cy="120" r="210" fill="url(#halo2)"/>
  <g mask="url(#artmask)">
{art}
  </g>
  <rect x="0" y="0" width="7" height="{H}" fill="url(#accent)"/>
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{c['border']}"/>
<text x="64" y="128" class="name">Satvik Praveen</text>
<rect x="66" y="146" width="150" height="4" rx="2" fill="url(#accent)"/>
<text x="64" y="192" class="tag">PhD Researcher  ·  Computer Vision  ·  NLP  ·  Generative AI  ·  Efficient ML</text>
<text x="64" y="228" class="sub">Ph.D. Computer Science &amp; Engineering, University of South Florida  ·  M.S. Data Science, Texas A&amp;M</text>
</svg>
'''


def banner(t):
    return build(t)

# ---------------------------------------------------------------- workflow
ICONS = {
    "db": '''<ellipse cx="0" cy="-9" rx="11" ry="4.5"/><path d="M-11 -9v18c0 2.5 4.9 4.5 11 4.5s11-2 11-4.5v-18"/><path d="M-11 0c0 2.5 4.9 4.5 11 4.5S11 2.5 11 0"/>''',
    "chip": '''<rect x="-9" y="-9" width="18" height="18" rx="3"/><rect x="-4" y="-4" width="8" height="8" rx="1.5"/><path d="M-3 -13v4M3 -13v4M-3 9v4M3 9v4M-13 -3h4M-13 3h4M9 -3h4M9 3h4"/>''',
    "chart": '''<path d="M-12 12h24"/><rect x="-10" y="0" width="5" height="10" rx="1"/><rect x="-2.5" y="-7" width="5" height="17" rx="1"/><rect x="5" y="-12" width="5" height="22" rx="1"/>''',
    "rocket": '''<path d="M0 -13c5 3 8 9 8 15l-3 3h-10l-3-3c0-6 3-12 8-15z"/><circle cx="0" cy="-3" r="2.5"/><path d="M-5 5l-5 3 2-6M5 5l5 3-2-6M-2 8l2 5 2-5"/>''',
}

def workflow(t):
    c = THEMES[t]
    W, H = 1180, 280
    stages = [
        ("db", "Data Ingestion", "Pipelines · validation · versioning"),
        ("chip", "Training & Tuning", "PyTorch · experiments · configs"),
        ("chart", "Evaluation & Ablations", "Benchmarks · metrics · rigor"),
        ("rocket", "Deployment & Monitoring", "Docker · AWS · HPRC · observability"),
    ]
    cw, ch, gap, x0, y0 = 255, 118, 30, 34, 96
    cards, links = [], []
    for i,(ic, title, sub) in enumerate(stages):
        x = x0 + i*(cw+gap)
        cards.append(f'''<g transform="translate({x},{y0})">
  <rect width="{cw}" height="{ch}" rx="14" class="card"/>
  <rect x="0" y="0" width="{cw}" height="4" rx="2" fill="url(#accent)" opacity=".9"/>
  <g transform="translate(30,52)" class="icon">{ICONS[ic]}</g>
  <text x="58" y="47" class="ttl">{esc(title)}</text>
  <text x="58" y="72" class="sub">{esc(sub)}</text>
  <text x="{cw-16}" y="{ch-12}" class="num" text-anchor="end">0{i+1}</text>
</g>''')
        if i < len(stages)-1:
            lx1 = x+cw; lx2 = x+cw+gap; ly = y0+ch/2
            links.append(f'''<line x1="{lx1+4}" y1="{ly}" x2="{lx2-6}" y2="{ly}" class="flow"/>
<path d="M{lx2-9} {ly-5} L{lx2-2} {ly} L{lx2-9} {ly+5}" class="arrow"/>''')
    # feedback loop from last card bottom to first card bottom
    fx1 = x0 + 3*(cw+gap) + cw/2; fx2 = x0 + cw/2; fy = y0+ch; loopy = fy+36
    loop = f'''<path d="M{fx1} {fy+4} V{loopy} H{fx2} V{fy+12}" class="loop"/>
<path d="M{fx2-5} {fy+18} L{fx2} {fy+8} L{fx2+5} {fy+18}" class="arrow"/>
<rect x="{(fx1+fx2)/2-76}" y="{loopy-11}" width="152" height="22" rx="11" class="pill"/>
<text x="{(fx1+fx2)/2}" y="{loopy+4}" class="pilltxt" text-anchor="middle">iterate · ablate · improve</text>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">ML Systems Workflow</title>
<desc id="desc">Data ingestion, training and tuning, evaluation and ablations, deployment and monitoring, with an iterate loop.</desc>
<defs>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{c['a1']}"/><stop offset="0.55" stop-color="{c['a3']}"/><stop offset="1" stop-color="{c['a2']}"/>
  </linearGradient>
  <style>
    .h1  {{ font: 700 22px {FONT}; fill: {c['text']}; }}
    .h2  {{ font: 400 14px {FONT}; fill: {c['muted']}; }}
    .card {{ fill: {c['panel']}; stroke: {c['border']}; }}
    .icon {{ fill: none; stroke: {c['a1']}; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }}
    .ttl {{ font: 600 15px {FONT}; fill: {c['text']}; }}
    .sub {{ font: 400 12px {FONT}; fill: {c['muted']}; }}
    .num {{ font: 700 12px {FONT}; fill: {c['border']}; letter-spacing: 1px; }}
    .flow {{ stroke: {c['a3']}; stroke-width: 2; stroke-dasharray: 6 6; animation: dash 1.2s linear infinite; }}
    .loop {{ fill: none; stroke: {c['a2']}; stroke-width: 1.6; stroke-dasharray: 5 6; opacity: .8; animation: dash 1.6s linear infinite; }}
    .arrow {{ fill: none; stroke: {c['a3']}; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }}
    .pill {{ fill: {c['bg']}; stroke: {c['border']}; }}
    .pilltxt {{ font: 500 11.5px {FONT}; fill: {c['muted']}; }}
    @keyframes dash {{ to {{ stroke-dashoffset: -24; }} }}
  </style>
</defs>
<rect width="{W}" height="{H}" rx="18" fill="{c['bg']}"/>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18" fill="none" stroke="{c['border']}"/>
<text x="34" y="44" class="h1">ML Systems Workflow</text>
<text x="34" y="68" class="h2">From raw data to deployed models — reproducible, rigorously evaluated, owned end-to-end</text>
{''.join(links)}
{''.join(cards)}
{loop}
</svg>
'''

# ---------------------------------------------------------------- interests
def interests(t):
    c = THEMES[t]
    W = H = 480; cx = cy = 240; R = 165
    sats = [
        ("Applied ML", "Deep Learning"),
        ("Computer Vision", "3D Reconstruction"),
        ("Multimodal AI", "Vision–Language"),
        ("NLP", "Large Language Models"),
        ("Data Analytics", "Visualization & Storytelling"),
        ("Model Deployment", "Scalable Workflows"),
    ]
    edges, boxes = [], []
    bw, bh = 160, 50
    for i,(l1,l2) in enumerate(sats):
        ang = math.radians(-90 + i*60)
        x = cx + R*math.cos(ang); y = cy + R*math.sin(ang)
        edges.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" class="edge" style="animation-delay:{i*0.4:.1f}s"/>')
        boxes.append(f'''<g transform="translate({x-bw/2:.1f},{y-bh/2:.1f})">
  <rect width="{bw}" height="{bh}" rx="12" class="box"/>
  <circle cx="14" cy="{bh/2}" r="3.5" class="dot"/>
  <text x="26" y="{bh/2-4}" class="l1">{esc(l1)}</text>
  <text x="26" y="{bh/2+12}" class="l2">{esc(l2)}</text>
</g>''')
    stars = "".join(
        f'<circle cx="{(i*97+31)%W}" cy="{(i*61+17)%H}" r="{1.1 if i%2 else 1.6}" class="star" style="animation-delay:{(i*0.7)%5:.1f}s"/>'
        for i in range(26))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">Areas of Interest</title>
<desc id="desc">Medical AI at the hub, connected to applied ML, computer vision, multimodal AI, NLP and LLMs, analytics, and deployment.</desc>
<defs>
  <radialGradient id="hub" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{c['a1']}" stop-opacity=".35"/><stop offset="1" stop-color="{c['a2']}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{c['a1']}"/><stop offset="1" stop-color="{c['a2']}"/>
  </linearGradient>
  <style>
    .edge {{ stroke: {c['a3']}; stroke-width: 1.4; stroke-dasharray: 4 7; stroke-opacity: .6; animation: dash 2.4s linear infinite; }}
    .ring {{ fill: none; stroke: {c['border']}; stroke-dasharray: 2 6; }}
    .box  {{ fill: {c['panel']}; stroke: {c['border']}; }}
    .dot  {{ fill: url(#accent); }}
    .l1   {{ font: 600 12.5px {FONT}; fill: {c['text']}; }}
    .l2   {{ font: 400 10.5px {FONT}; fill: {c['muted']}; }}
    .hubc {{ fill: {c['panel']}; stroke: url(#accent); stroke-width: 2.5; }}
    .hub1 {{ font: 700 15px {FONT}; fill: {c['text']}; }}
    .hub2 {{ font: 400 11px {FONT}; fill: {c['muted']}; }}
    .star {{ fill: {c['a3']}; opacity: .35; animation: twinkle 5s ease-in-out infinite; }}
    @keyframes dash {{ to {{ stroke-dashoffset: -22; }} }}
    @keyframes twinkle {{ 0%,100% {{ opacity:.15 }} 50% {{ opacity:.6 }} }}
  </style>
</defs>
<rect width="{W}" height="{H}" rx="20" fill="{c['bg']}"/>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="20" fill="none" stroke="{c['border']}"/>
{stars}
<circle cx="{cx}" cy="{cy}" r="{R}" class="ring"/>
<circle cx="{cx}" cy="{cy}" r="120" fill="url(#hub)"/>
{''.join(edges)}
<circle cx="{cx}" cy="{cy}" r="58" class="hubc"/>
<text x="{cx}" y="{cy-2}" class="hub1" text-anchor="middle">Medical AI</text>
<text x="{cx}" y="{cy+16}" class="hub2" text-anchor="middle">&amp; Healthcare</text>
{''.join(boxes)}
</svg>
'''

# ---------------------------------------------------------------- compass (guiding principles)
def compass(t):
    c = THEMES[t]
    W, H = 380, 340; cx, cy = 190, 170; R = 92
    ticks = []
    for i in range(72):
        a = math.radians(i*5)
        big = i % 18 == 0
        mid = i % 6 == 0
        r1 = R-(12 if big else 8 if mid else 4)
        x1 = cx + r1*math.cos(a); y1 = cy + r1*math.sin(a)
        x2 = cx + R*math.cos(a); y2 = cy + R*math.sin(a)
        ticks.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{"tb" if big else "tm" if mid else "ts"}"/>')
    labels = [
        (cx, 34, "middle", "First Principles"),
        (cx+R+12, cy+4, "start", "Impact"),
        (cx, cy+R+30, "middle", "Clarity"),
        (cx-R-12, cy+4, "end", "Ownership"),
    ]
    lab = "".join(f'<text x="{x}" y="{y}" text-anchor="{an}" class="lab">{esc(s)}</text>' for x,y,an,s in labels)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">Guiding Principles</title>
<desc id="desc">A compass whose cardinal points read First Principles, Impact, Clarity, and Ownership.</desc>
<defs>
  <linearGradient id="needle" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{c['a1']}"/><stop offset="1" stop-color="{c['a2']}"/>
  </linearGradient>
  <radialGradient id="face" cx="0.5" cy="0.4" r="0.6">
    <stop offset="0" stop-color="{c['panel2']}"/><stop offset="1" stop-color="{c['panel']}"/>
  </radialGradient>
  <style>
    .ts {{ stroke: {c['border']}; stroke-width: 1; }}
    .tm {{ stroke: {c['muted']}; stroke-width: 1.2; opacity: .8; }}
    .tb {{ stroke: {c['a3']}; stroke-width: 2; }}
    .lab {{ font: 600 12.5px {FONT}; fill: {c['text']}; }}
    .card {{ font: 700 11px {FONT}; fill: {c['muted']}; letter-spacing: 1.5px; }}
    .needle {{ transform-origin: {cx}px {cy}px; animation: sway 6s ease-in-out infinite; }}
    @keyframes sway {{ 0%,100% {{ transform: rotate(-14deg) }} 50% {{ transform: rotate(14deg) }} }}
  </style>
</defs>
<rect width="{W}" height="{H}" rx="20" fill="{c['bg']}"/>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="20" fill="none" stroke="{c['border']}"/>
<circle cx="{cx}" cy="{cy}" r="{R+2}" fill="url(#face)" stroke="{c['border']}"/>
{''.join(ticks)}
<circle cx="{cx}" cy="{cy}" r="{R-18}" fill="none" stroke="{c['border']}" stroke-dasharray="3 5"/>
<text x="{cx}" y="{cy-R+38}" text-anchor="middle" class="card">N</text>
<text x="{cx+R-32}" y="{cy+4}" text-anchor="middle" class="card">E</text>
<text x="{cx}" y="{cy+R-28}" text-anchor="middle" class="card">S</text>
<text x="{cx-R+32}" y="{cy+4}" text-anchor="middle" class="card">W</text>
<g class="needle">
  <path d="M{cx} {cy-66} L{cx+9} {cy} L{cx-9} {cy} Z" fill="url(#needle)"/>
  <path d="M{cx} {cy+66} L{cx+9} {cy} L{cx-9} {cy} Z" fill="{c['border']}"/>
</g>
<circle cx="{cx}" cy="{cy}" r="7" fill="{c['bg']}" stroke="{c['a1']}" stroke-width="2.5"/>
{lab}
</svg>
'''

for t in THEMES:
    write("banner", t, banner(t))
