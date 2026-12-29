"""One endless zoom, always looking straight down.

Every step down happens for a reason you can see: through the clouds to a town, into its car park, to a phone in
someone's hands, through the glass to the servers that answer it, into the leader's disk where the log is kept as bits,
and into the dark of an empty bit, where there are stars, and Earth again.

Each scene holds a small window onto the next one. Zooming into that window grows the scene until the window fills the
frame, while the next scene grows inside it around the same fixed point, so the two always line up. In a scene, class
"x" marks what melts away on the way down and class "y" what shows through.
"""
import json
import math
import random
import re
from pathlib import Path

import live
from svg import DATA, Doc, wrap

W, H = 840, 440          # the frame on a desktop; phones get a 440 square
N = 6
BAR = "#111019"
INDIA = (78.4, 21.4)

PROJECTS = [
    dict(key="earth", name="Geospatial API", repo="Geospatial-file-measurement-API", scale="12,742 km", tech="Python, FastAPI",
         hero="Give it a survey file and it works out how big the land really is. Each plot gets its own map projection, so it stays within {area}%.",
         tile="Upload a survey file and get the real areas and lengths back, wherever the land is.", short="How big is this land, really?"),
    dict(key="town", name="LPIE", repo="Loan-Performance-Intelligence-Engine", scale="a town", tech="Python, LightGBM",
         hero="Goes through {loans} million months of home loan history to predict which loans will be late, default or get paid off early, and why.",
         tile="Predicts which home loans will be late, default or get paid off early.", short="Which home loans will be late?"),
    dict(key="carpark", name="gatehouse", repo="gatehouse", scale="a car park", tech="TypeScript, Postgres",
         hero="Runs the car park at a mall. If {cars} cars turn up at the same moment, each one still gets its own bay.",
         tile="Check-in, bays, billing and a live floor plan for a mall car park.", short="Runs a mall car park"),
    dict(key="phone", name="Handoff", repo="Handoff", scale="a phone", tech="Python",
         hero="An airline support agent. It looks up how similar questions were answered before, and hands you to a person when it should.",
         tile="Airline support that looks up past answers, and hands you to a person when it should.", short="Support that knows when to hand over"),
    dict(key="servers", name="raft-kv", repo="Raft_Consensus_Algorithm", scale="a server room", tech="Go, gRPC",
         hero="My own Raft, written in Go. Five servers keep the same log. If the leader dies, writes are back in {back} ms with nothing lost.",
         tile="My own Raft, written from scratch. It keeps your data safe when a server dies.", short="Five servers, one log"),
    dict(key="bits", name="Bitcoin tools", repo="chainlens-explorer", also=("txforge", "sherlock-chain-analysis"), scale="640 bits", tech="JavaScript, TypeScript, Python",
         hero=None, tile="chainlens reads raw blocks, txforge builds transactions, sherlock traces them.", short="Bitcoin from the raw bytes"),
]

CITIES = """72.9 19.1 77.2 28.6 88.4 22.6 80.3 13.1 77.6 13 78.5 17.4 72.6 23 73.9 18.5 75.8 26.9 80.9 26.8 67 24.9 74.3 31.5 73 33.7 69.2 34.5 51.4 35.7 44.4 33.3 55.3 25.2
46.7 24.7 39.2 21.5 31.2 30 29.9 31.2 28.9 41 32.9 39.9 23.7 38 12.5 41.9 9.2 45.5 2.3 48.9 -.1 51.5 4.9 52.4 13.4 52.5 21 52.2 30.5 50.5 37.6 55.8 30.3 59.9 24.9 60.2 18.1 59.3 12.6 55.7
-3.7 40.4 -9.1 38.7 -7.6 33.6 3 36.8 10.2 36.8 3.4 6.5 7.5 9.1 -.2 5.6 -4 5.3 -17.4 14.7 36.8 -1.3 39.3 -6.8 38.7 9 32.6 15.6 32.6 .3 28 -26.2 18.4 -33.9 31 -29.9 13.2 -8.8 15.3 -4.3
90.4 23.8 85.3 27.7 79.9 6.9 96.2 16.8 100.5 13.8 101.7 3.1 103.8 1.4 106.8 -6.2 105.8 21 106.7 10.8 114.2 22.3 121.5 31.2 116.4 39.9 113.3 23.1 104.1 30.7 106.5 29.6 114.3 30.6 108.9 34.3
121.5 25 121 14.6 127 37.6 129 35.2 69.3 41.3 76.9 43.2 82.9 55 60.6 56.8 47.5 -18.9 49.9 40.4 44.8 41.7 35.2 31.8 35.5 33.9 115.9 -31.9""".split()
CITIES = [(float(CITIES[i]), float(CITIES[i + 1])) for i in range(0, len(CITIES), 2)]


def closed(pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"


def night(svg, dark):
    """The same drawing by moonlight: every colour loses warmth, none of them turn grey."""
    def f(m):
        c = [int(m[1][i:i + 2], 16) for i in (0, 2, 4)] if len(m[1]) == 6 else [int(x * 2, 16) for x in m[1]]
        return "#" + "".join(f"{round(v * (1 - dark * (1 - k))):02x}" for v, k in zip(c, (.37, .43, .73)))
    return re.sub(r"#([0-9a-f]{6}|[0-9a-f]{3})\b", f, svg) if dark else svg


def darkness(sun):
    """0 by day, 1 by night, over India."""
    return round(max(0, min(1, (4 - live.altitude(*INDIA, sun)) / 12)), 2)


# ---------- Earth: real coastlines, UTM zones, and the night where it is night now ----------
def earth(d, st, small=False):
    w = 440 if small else W
    R, cx, cy, lon0, lat0 = (214, 214, 226, 66, 12) if small else (300, 470, 292, 58, 8)
    lo, la0 = math.radians(lon0), math.radians(lat0)

    def turn(lon, lat):
        """(x, y, towards us) on a unit sphere."""
        l, p = math.radians(lon) - lo, math.radians(lat)
        return (math.cos(p) * math.sin(l), math.cos(la0) * math.sin(p) - math.sin(la0) * math.cos(p) * math.cos(l),
                math.sin(la0) * math.sin(p) + math.cos(la0) * math.cos(p) * math.cos(l))

    def proj(lon, lat):
        x, y, z = turn(lon, lat)
        if z < 0:
            k = math.hypot(x, y) or 1
            x, y = x / k, y / k
        return cx + R * x, cy - R * y, z

    topo = json.loads((DATA / "land.json").read_text())
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for a in topo["arcs"]:
        x = y = 0
        o = []
        for dx, dy in a:
            x += dx
            y += dy
            o.append((x * sx + tx, y * sy + ty))
        arcs.append(o)
    land = ""
    for g in topo["objects"]["land"]["geometries"]:
        for rings in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]):
            for ring in rings:
                pts = []
                for i in ring:
                    seg = arcs[i] if i >= 0 else arcs[~i][::-1]
                    pts += seg[1:] if pts else seg
                pr = [proj(*q) for q in pts]
                if max(q[2] for q in pr) > 0:
                    land += closed([q[:2] for q in pr])
    d.defs.append('<radialGradient id="sea" cx=".4" cy=".34" r=".8"><stop offset="0" stop-color="#3f7bff"/><stop offset=".6" stop-color="#1d47c9"/><stop offset="1" stop-color="#112a86"/></radialGradient>'
                  '<radialGradient id="halo"><stop offset=".84" stop-color="#7fb0ff" stop-opacity=".55"/><stop offset="1" stop-color="#7fb0ff" stop-opacity="0"/></radialGradient>')
    r = random.Random(4)
    s = f'<rect x="-10" y="-10" width="{w + 20}" height="{H + 20}" fill="#070b22"/>'
    s += "".join(f'<circle cx="{r.uniform(0, w):.0f}" cy="{r.uniform(0, H):.0f}" r="{r.choice([.6, .8, 1.1, 1.5])}" fill="#fff" opacity="{r.uniform(.3, .9):.1f}"/>' for _ in range(w // 8))
    s += f'<circle cx="{cx}" cy="{cy}" r="{R * 1.13:.0f}" fill="url(#halo)"/><circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#sea)"/><path d="{land}" fill="#f2dfb8"/>'
    grid = ""
    for lon in range(-180, 180, 6):
        seg = [q for q in (proj(lon, a) for a in range(-80, 85, 8)) if q[2] > 0]
        if len(seg) > 2:
            grid += "M" + "L".join(f"{q[0]:.1f} {q[1]:.1f}" for q in seg)
    s += f'<path d="{grid}" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width=".7"/>'
    zone = [proj(78, a) for a in range(-80, 85, 4)] + [proj(84, a) for a in range(84, -81, -4)]
    # night: everywhere the sun is this far below the horizon, a little darker each step
    S = turn(*st["sun"])
    flat = math.hypot(S[0], S[1]) or 1e-9
    A = (-S[1] / flat, S[0] / flat, 0)
    B = (S[1] * A[2] - S[2] * A[1], S[2] * A[0] - S[0] * A[2], S[0] * A[1] - S[1] * A[0])
    if B[2] < 0:
        B = tuple(-v for v in B)
    for dip in (0, 3, 6, 9, 12):
        k, m = -math.sin(math.radians(dip)), math.cos(math.radians(dip))
        ring = [tuple(k * S[j] + m * (math.cos(t) * A[j] + math.sin(t) * B[j]) for j in range(3)) for t in (math.tau * i / 180 for i in range(180))]
        front = [p[2] > 0 for p in ring]
        if all(front):
            edge = [p[:2] for p in ring]
        elif not any(front):
            if S[2] > 0:
                continue
            edge = [(math.cos(math.tau * i / 90), math.sin(math.tau * i / 90)) for i in range(90)]
        else:
            i0 = next(i for i in range(180) if front[i] and not front[i - 1])
            arc = [ring[(i0 + i) % 180] for i in range(180) if front[(i0 + i) % 180]]
            a1, a0 = math.atan2(arc[-1][1], arc[-1][0]), math.atan2(arc[0][1], arc[0][0])
            dark = math.atan2(-S[1], -S[0])
            sweep = (a0 - a1) % math.tau
            if (dark - a1) % math.tau > sweep:
                sweep -= math.tau
            edge = [p[:2] for p in arc] + [(math.cos(a1 + sweep * i / 60), math.sin(a1 + sweep * i / 60)) for i in range(61)]
        s += f'<path d="{closed([(cx + R * x, cy - R * y) for x, y in edge])}" fill="#0c1c66" opacity=".2"/>'
    lights = ""
    for c in CITIES:
        q = proj(*c)
        if q[2] > .08 and live.altitude(*c, st["sun"]) < -5:
            lights += f'<circle cx="{q[0]:.1f}" cy="{q[1]:.1f}" r="{1.7 if small else 2.1}"/>'
    s += f'<path class="x" d="{closed([q[:2] for q in zone if q[2] > 0])}" fill="#ff5a36" fill-opacity=".8"/>'
    s += f'<g class="x" fill="#ffd98a">{lights}</g>'
    x, y, _ = proj(*INDIA)
    s += f'<g class="x"><circle class="ping" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="#fff" stroke-width="1.8"/><circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#fff"/></g>'
    d.css.append(".ping{transform-box:fill-box;transform-origin:center;animation:ping 2.2s ease-out infinite}@keyframes ping{0%{transform:scale(.3);opacity:1}100%{transform:scale(2.4);opacity:0}}")
    pw = 34
    return dict(svg=s, x=x - pw / 2, y=y - pw * H / W / 2, r=pw / W, crop=0, melt=(.05, .4), show=(.6, .605))


# ---------- a town: every home is a loan ----------
def countryside():
    """Fields all round the town, for the moment the clouds clear."""
    r = random.Random(7)
    paths, rows = {}, ""
    y = -760
    while y < H + 760:
        h, x = r.choice([90, 120, 150]), -1400
        while x < W + 1400:
            w = r.choice([110, 160, 220])
            if not (x + w > -10 and x < W + 10 and y + h > -10 and y < H + 10):
                c = r.choice(["#e6cf8f", "#d3c274", "#b7c46f", "#93b765", "#7aa65c", "#efdcaa"])
                paths.setdefault(c, []).append(f"M{x} {y}h{w - 8}v{h - 8}h-{w - 8}z")
                if r.random() < .4:
                    rows += "".join(f"M{x + 8} {y + k}h{w - 24}" for k in range(12, h - 12, 14))
            x += w
        y += h
    return (f'<rect x="-1400" y="-760" width="{W + 2800}" height="{H + 1520}" fill="#cdbb7d"/>' + "".join(f'<path d="{"".join(v)}" fill="{k}"/>' for k, v in paths.items())
            + f'<path d="{rows}" stroke="#7d6a34" stroke-opacity=".25" stroke-width="3"/>'
            + f'<path d="M-1400 700C-700 480-300 760 200 640S900 560 1200 760S1800 500 {W + 1400} 620" fill="none" stroke="#5b9be8" stroke-width="54"/>')


def town(d, st, small=False):
    r = random.Random(12)
    dark = st["dark"]
    s = countryside() + f'<rect x="-10" y="-10" width="{W + 20}" height="{H + 20}" fill="#f2dfb8"/>'
    lot = (330, 128, 172, 172 * H / W)
    rx, ry = [96, 300, 566, 748], [84, 252, 372]
    s += "".join(f'<rect x="{x - 11}" y="-760" width="22" height="{H + 1520}" fill="#fff7e6"/>' for x in rx)
    s += "".join(f'<rect x="-1400" y="{y - 11}" width="{W + 2800}" height="22" fill="#fff7e6"/>' for y in ry)
    tones = [("#ff6b4a", "#e2482c", "#ff8a6c", "#c93a20"), ("#ef8f5b", "#d87440", "#ffab7c", "#bb5d2d"), ("#3a4fd8", "#2a3bb4", "#5b70f2", "#1f2d8f"), ("#ffc04d", "#eaa02b", "#ffd37f", "#cc8518")]
    glow, trees = "", ""

    def house(x, y, w, h):
        a, b, c, e = tones[r.choices([0, 1, 2, 3], [5, 4, 2, 2])[0]]
        k = min(w, h) / 2
        q = f'<rect x="{x + 6}" y="{y + 7}" width="{w}" height="{h}" fill="#a5743f" opacity=".45"/>'
        if w >= h:
            return q + (f'<path d="M{x} {y}h{w}l-{k} {k}h-{w - 2 * k}z" fill="{c}"/><path d="M{x} {y + h}h{w}l-{k} -{k}h-{w - 2 * k}z" fill="{b}"/>'
                        f'<path d="M{x} {y}l{k} {k}l-{k} {k}z" fill="{a}"/><path d="M{x + w} {y}l-{k} {k}l{k} {k}z" fill="{e}"/>')
        return q + (f'<path d="M{x} {y}h{w}l-{k} {k}z" fill="{c}"/><path d="M{x} {y + h}h{w}l-{k} -{k}z" fill="{b}"/>'
                    f'<path d="M{x} {y}l{k} {k}v{h - 2 * k}l-{k} {k}z" fill="{a}"/><path d="M{x + w} {y}l-{k} {k}v{h - 2 * k}l{k} {k}z" fill="{e}"/>')

    xs, ys = [-10] + rx + [W + 10], [-10] + ry + [H + 10]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            x0, x1, y0, y1 = xs[i] + 19, xs[i + 1] - 19, ys[j] + 19, ys[j + 1] - 19
            if (i, j) == (2, 1):
                continue
            x = x0
            while x < x1 - 24:
                w, y = r.choice([30, 36, 42]), y0
                while y < y1 - 20:
                    h = r.choice([26, 30, 38])
                    if y + h > y1 + 6 or x + w > x1 + 6:
                        break
                    if r.random() < .84:
                        s += house(round(x), round(y), w, h)
                        if r.random() < .6:
                            glow += f'<rect x="{x + w * .5 - 7:.0f}" y="{y + h + 1:.0f}" width="14" height="4.5" rx="1.5"/>'
                    else:
                        for _ in range(3):
                            tx, ty = x + r.uniform(4, w - 4), y + r.uniform(4, h - 4)
                            trees += (f'<circle cx="{tx + 3:.0f}" cy="{ty + 4:.0f}" r="8" fill="#a5743f" opacity=".4"/><circle cx="{tx:.0f}" cy="{ty:.0f}" r="8" fill="#1f8a70"/>'
                                      f'<circle cx="{tx - 2:.0f}" cy="{ty - 2:.0f}" r="4" fill="#3bb08f"/>')
                    y += h + 13
                x += w + 14
    s += '<rect x="327" y="108" width="226" height="136" fill="#a5743f" opacity=".45"/><rect x="319" y="100" width="226" height="133" fill="#fffaf0"/>'
    s += f'<rect x="{lot[0] - 3}" y="{lot[1] - 3}" width="{lot[2] + 6}" height="{lot[3] + 6}" fill="#38335c"/>'
    s += "".join(f'<path d="M{lot[0] + 6 + 20 * k} {lot[1]}v26M{lot[0] + 6 + 20 * k} {lot[1] + lot[3]:.0f}v-26" stroke="#fff" stroke-opacity=".7"/>' for k in range(9))
    s += "".join(f'<rect x="514" y="{y}" width="20" height="20" fill="#dfe6f5" stroke="#b9c4dd"/><circle cx="524" cy="{y + 10}" r="6" fill="#b9c4dd"/>' for y in (136, 166, 196)) + trees
    sky = "".join(f'<rect x="{x}" y="107" width="15" height="13" fill="{{}}"/>' for x in range(332, 530, 24))
    s += sky.replace("{}", "#9fc9ff")
    if dark:
        d.defs.append('<radialGradient id="lamp"><stop offset="0" stop-color="#ffd98a" stop-opacity=".65"/><stop offset="1" stop-color="#ffd98a" stop-opacity="0"/></radialGradient>')
        s = night(s, dark)
        s += f'<g opacity="{dark}"><g fill="#ffd98a">{glow}</g>{sky.replace("{}", "#ffe9b8")}'
        s += "".join(f'<circle cx="{x}" cy="{y}" r="24" fill="url(#lamp)"/>' for x in rx for y in (20, 84, 168, 252, 312, 372, 430))
        s += "".join(f'<circle cx="{x}" cy="{y}" r="24" fill="url(#lamp)"/>' for y in ry for x in (32, 165, 232, 366, 433, 500, 657, 812)) + "</g>"
    return dict(svg=s, x=lot[0], y=lot[1], r=lot[2] / W, crop=196 if small else 0, melt=None, show=None)


# ---------- the car park ----------
def carpark(d, st, small=False):
    dark = st["dark"]
    s = f'<rect x="-10" y="-10" width="{W + 20}" height="{H + 20}" fill="#38335c"/>'
    s += "".join(f'<rect x="{x}" y="-10" width="4" height="150" fill="#fff" opacity=".85"/><rect x="{x}" y="300" width="4" height="150" fill="#fff" opacity=".85"/>' for x in range(18, 840, 100))

    def car(x, y, col, roof, flip=False):
        g = f'<g transform="translate({x} {y}){" rotate(180 34 66)" if flip else ""}"><rect x="6" y="7" width="68" height="132" rx="19" fill="#17132e" opacity=".5"/>'
        g += "".join(f'<rect x="{a}" y="{b}" width="8" height="22" rx="3" fill="#120f24"/>' for a, b in ((-3, 22), (63, 22), (-3, 92), (63, 92)))
        g += (f'<rect width="68" height="132" rx="18" fill="{col}"/><path d="M8 30Q34 18 60 30L55 50Q34 44 13 50Z" fill="#1b1a38"/><path d="M13 108Q34 114 55 108L59 119Q34 126 9 119Z" fill="#1b1a38"/>'
              f'<rect x="13" y="52" width="42" height="54" rx="7" fill="{roof}"/><path d="M8 34L11 52V104L8 114Z M60 34L57 52V104L60 114Z" fill="#1b1a38"/>'
              '<rect x="7" y="3" width="13" height="6" rx="3" fill="#fff3c4"/><rect x="48" y="3" width="13" height="6" rx="3" fill="#fff3c4"/>')
        return g + "</g>"

    pal = [("#ff6b4a", "#e2482c"), ("#ffc04d", "#eaa02b"), ("#f4f1ff", "#d9d3f2"), ("#4d7bff", "#2f5be0"), ("#2fbf9b", "#1f9c7d")]
    s += "".join(car(38 + 100 * i, 4, *pal[k]) for i, k in enumerate([2, None, 0, 3, 1, None, 4, 2]) if k is not None)
    s += "".join(car(38 + 100 * i, 304, *pal[k], flip=True) for i, k in enumerate([1, 3, None, 2, None, 0, 2, 4]) if k is not None)
    s += "".join(f'<path d="M{x} 216h42v-9l20 15l-20 15v-9h-42z" fill="#fff" opacity=".3"/>' for x in (60, 330))
    # someone has just parked, and is on their phone
    px, py, pw, ph = 640, 236, 14, 28
    s += (f'<ellipse cx="{px + 5}" cy="{py + 7}" rx="27" ry="13" fill="#17132e" opacity=".5"/>'
          f'<path d="M{px - 18} {py}Q{px - 21} {py - 18} {px - 9} {py - 27}M{px + 18} {py}Q{px + 21} {py - 18} {px + 9} {py - 27}" fill="none" stroke="#b9784f" stroke-width="7" stroke-linecap="round"/>'
          f'<path d="M{px - 18} {py}Q{px - 20} {py - 9} {px - 18} {py - 14}M{px + 18} {py}Q{px + 20} {py - 9} {px + 18} {py - 14}" fill="none" stroke="#ffc04d" stroke-width="10" stroke-linecap="round"/>'
          f'<rect x="{px - 24}" y="{py - 9}" width="48" height="19" rx="9.5" fill="#ffc04d"/><circle cx="{px}" cy="{py - 1}" r="10" fill="#2a1a18"/><path d="M{px - 5} {py - 7}q5-4 10 0" fill="none" stroke="#5a3a30" stroke-width="2" stroke-linecap="round"/>')
    if dark:
        d.defs.append('<radialGradient id="pool"><stop offset="0" stop-color="#ffe3a3" stop-opacity=".5"/><stop offset="1" stop-color="#ffe3a3" stop-opacity="0"/></radialGradient>'
                      '<radialGradient id="glow"><stop offset="0" stop-color="#dcd6ff" stop-opacity=".7"/><stop offset="1" stop-color="#dcd6ff" stop-opacity="0"/></radialGradient>')
        s = night(s, dark * .75) + f'<g opacity="{dark}">' + "".join(f'<circle cx="{x}" cy="222" r="150" fill="url(#pool)"/>' for x in (120, 420, 720)) + f'<circle cx="{px}" cy="{py - 38}" r="34" fill="url(#glow)"/></g>'
    top = py - 24 - ph
    s += f'<rect x="{px - pw / 2 - .7}" y="{top - .7}" width="{pw + 1.4}" height="{ph + 1.4}" rx="2.2" fill="#0b0a18"/><rect x="{px - pw / 2}" y="{top}" width="{pw}" height="{ph}" rx="1.6" fill="#f4f1ff"/>'
    # one more arrives and takes the free bay
    beam = f'<path d="M12 4L-14 -120H50L22 4Z M46 4L22 -120H84L56 4Z" fill="#fff3c4" opacity="{.22 * dark:.2f}"/>' if dark else ""
    s += f'<g class="park"><g class="turn"><g transform="translate(-34 -66)">{beam}{car(0, 0, "#ffd9ec", "#f3b3d3")}</g></g></g>'
    d.css.append(".park{animation:park 7s cubic-bezier(.5,0,.3,1) infinite;transform:translate(472px,370px)}@keyframes park{0%{transform:translate(-90px,222px)}45%{transform:translate(436px,222px)}70%,100%{transform:translate(472px,370px)}}"
                 ".turn{animation:turn 7s cubic-bezier(.5,0,.3,1) infinite;transform:rotate(180deg)}@keyframes turn{0%,38%{transform:rotate(90deg)}66%,100%{transform:rotate(180deg)}}")
    k = pw / (440 if small else W)
    return dict(svg=s, x=px - pw / 2, y=top + BEZEL[small] * k, r=k, crop=350 if small else 0, melt=None, show=None)


# ---------- the phone: a chat, and through the glass, the servers that answer it ----------
BEZEL = {False: 100, True: 74}      # how much of the screen sits above the frame


def phone(d, st, small=False):
    ink, blue = "#1b1a38", "#4630e0"
    w = 440 if small else W
    y0, tall = -BEZEL[small], w * 2
    k = w / 440
    s = f'<rect y="{y0}" width="{w}" height="{tall}" rx="{50 * k:.0f}" fill="#f4f1ff"/>'
    keys = f'<g fill="#fff">'
    ky = y0 + tall - 262 * k
    for row, n in enumerate((10, 9, 7)):
        gap = 41 * k
        x0 = (w - n * gap) / 2
        keys += "".join(f'<rect x="{x0 + j * gap + 3 * k:.0f}" y="{ky + row * 54 * k:.0f}" width="{35 * k:.0f}" height="{44 * k:.0f}" rx="{6 * k:.0f}"/>' for j in range(n))
    keys += f'<rect x="{110 * k:.0f}" y="{ky + 162 * k:.0f}" width="{220 * k:.0f}" height="{44 * k:.0f}" rx="{6 * k:.0f}"/></g>'
    keys = f'<path d="M0 {ky - 14 * k:.0f}h{w}V{y0 + tall - 50 * k:.0f}a{50 * k:.0f} {50 * k:.0f} 0 0 1 -{50 * k:.0f} {50 * k:.0f}H{50 * k:.0f}a{50 * k:.0f} {50 * k:.0f} 0 0 1 -{50 * k:.0f} -{50 * k:.0f}z" fill="#d9d4ee"/>' + keys
    island = f'<rect x="{w / 2 - 50 * k:.0f}" y="{y0 + 12 * k:.0f}" width="{100 * k:.0f}" height="{(24 if small else 26) * k:.0f}" rx="{13 * k:.0f}" fill="#0b0a18"/>'
    head = lambda h: f'<path d="M0 {h}V{y0 + 50 * k:.0f}a{50 * k:.0f} {50 * k:.0f} 0 0 1 {50 * k:.0f} -{50 * k:.0f}H{w - 50 * k:.0f}a{50 * k:.0f} {50 * k:.0f} 0 0 1 {50 * k:.0f} {50 * k:.0f}V{h}z" fill="#fff"/>'
    if small:
        s += head(62) + '<circle cx="42" cy="31" r="18" fill="#ff6b4a"/><path d="M31 35l23-11-7 21-6-8z" fill="#fff"/>' + d.txt(72, 38, "Airline support", "b", 21, ink)
        s += '<rect x="20" y="86" width="322" height="88" rx="22" fill="#fff"/><path d="M20 136v50l28-20z" fill="#fff"/>'
        s += d.txt(42, 122, "my bag never made it to", "r", 23, ink) + d.txt(42, 152, "SFO, who do I talk to?", "r", 23, ink)
        s += '<rect x="42" y="194" width="152" height="34" rx="17" fill="#ddd6ff"/>' + d.txt(118, 217, "track baggage", "b", 17, "#4630b8", "middle")
        s += f'<rect x="84" y="250" width="336" height="88" rx="22" fill="{blue}"/><path d="M420 300v50l-28-20z" fill="{blue}"/>'
        s += d.txt(106, 286, "Sorry about that. Send me your", "r", 21, "#fff") + d.txt(106, 315, "bag tag and I'll trace it now.", "r", 21, "#fff")
        s += f'<rect x="125" y="372" width="190" height="46" rx="23" fill="none" stroke="{blue}" stroke-width="2"/>' + d.txt(220, 401, "Talk to a person", "b", 18, blue, "middle")
        x, y, pw = 100, 100, 240
    else:
        s += head(66) + '<circle cx="52" cy="33" r="19" fill="#ff6b4a"/><path d="M40 37l24-11-7 22-6-8z" fill="#fff"/>' + d.txt(84, 40, "Airline support", "b", 20, ink)
        s += '<rect x="36" y="96" width="438" height="92" rx="24" fill="#fff"/><path d="M36 150v52l30-20z" fill="#fff"/>'
        s += d.txt(64, 134, "my bag never made it to SFO,", "r", 23, ink) + d.txt(64, 165, "who do I talk to?", "r", 23, ink)
        s += '<rect x="64" y="206" width="164" height="34" rx="17" fill="#ddd6ff"/>' + d.txt(146, 229, "track baggage", "b", 16, "#4630b8", "middle")
        s += f'<rect x="330" y="254" width="474" height="92" rx="24" fill="{blue}"/><path d="M804 306v54l-30-20z" fill="{blue}"/>'
        s += d.txt(358, 292, "Sorry about that. Send me your bag tag", "r", 23, "#fff") + d.txt(358, 323, "number and I'll trace it now.", "r", 23, "#fff")
        s += f'<rect x="36" y="372" width="196" height="44" rx="22" fill="none" stroke="{blue}" stroke-width="2"/>' + d.txt(134, 401, "Talk to a person", "b", 17, blue, "middle")
        s += d.txt(804, 401, f"from {st['facts']['replies']} past replies", "r", 16, "#6b678c", "end")
        x, y, pw = 240, 126, 360
    ui = s + island + keys + d.txt(66 * k, y0 + 30 * k, st["clock"], "b", round(17 * k), ink, "middle")
    ph = pw * H / w
    # through the glass: the room the reply comes from, an aisle between rows of racks
    b = f'<rect y="{y0}" width="{w}" height="{tall}" rx="{50 * k:.0f}" fill="{FLOOR}"/>'
    t = 60 * pw / w
    lines = "".join(f"M{gx:.2f} {y0 + 20}V{y0 + tall - 20:.0f}" for gx in (x + t * j for j in range(-40, 60)) if 0 < gx < w)
    lines += "".join(f"M0 {gy:.2f}H{w}" for gy in (y + t * j for j in range(-40, 120)) if y0 + 20 < gy < y0 + tall - 20)
    b += f'<path d="{lines}" stroke="{TILE}" stroke-width="{1.5 * pw / w:.2f}"/>'
    rw, rh = 34 * k, 48 * k
    for ry in [y - 14 * k - rh] + [y + ph + 14 * k + j * (rh + 46 * k) for j in range(7)]:
        if y0 < ry and ry + rh < y0 + tall:
            for j in range(12):
                rx = (w - 12 * (rw + 1.5 * k)) / 2 + j * (rw + 1.5 * k)
                b += f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="{2 * k:.1f}" fill="#39495a"/><path d="{"".join(f"M{rx + 6 * k:.1f} {ry + q * k:.1f}h{rw - 12 * k:.1f}" for q in range(9, 38, 5))}" stroke="#1a2430" stroke-width="{2.2 * k:.1f}"/><circle cx="{rx + rw / 2:.1f}" cy="{ry + rh - 4.5 * k:.1f}" r="{1.3 * k:.1f}" fill="{"#ff6b4a" if (j * 7 + int(ry)) % 11 == 0 else "#7fe0cf"}"/>'
    return dict(svg=f'<g class="y" opacity="0">{b}</g><g class="x">{ui}</g>', x=x, y=y, r=pw / w, crop=0, melt=(-.25, .3), show=(0, .3))


# ---------- five servers in a room, lids off ----------
FLOOR, TILE = "#1b2733", "#263545"


def servers(d, st, small=False):
    w = 440 if small else W
    s = f'<rect x="-10" y="-10" width="{w + 20}" height="{H + 20}" fill="{FLOOR}"/>'
    s += f'<path d="{"".join(f"M{x} -10V{H + 10}" for x in range(0, w + 1, 60))}{"".join(f"M-10 {y}H{w + 10}" for y in range(0, H + 1, 60))}" stroke="{TILE}" stroke-width="1.5"/>'
    P = [(220, 68), (358, 190), (334, 362), (106, 362), (82, 190)] if small else [(420, 76), (700, 156), (640, 356), (200, 356), (140, 156)]
    cw, ch = (144, 112) if small else (184, 118)
    hub = (220, 276) if small else (420, 262)
    # every server is wired to the switch in the middle
    def wire(i):
        x, y = P[i]
        if i == 0:
            return f"M{x} {y}V{hub[1]}"
        q = hub[0] + (18 if x > hub[0] else -18) * (1 if i in (1, 4) else 1.8)
        turn = 14 if x > q else -14
        if i in (1, 4):
            return f"M{x} {y + 34}H{q + turn}Q{q} {y + 34} {q} {y + 48}V{hub[1]}"
        return f"M{x} {y - 20}H{q + turn}Q{q} {y - 20} {q} {y - 34}V{hub[1]}"
    s += "".join(f'<path d="{wire(i)}" fill="none" stroke="{"#ff6b4a" if i == 0 else "#4f8fd6"}" stroke-width="4"/>' for i in range(5))
    s += "".join(f'<path class="{"up" if i == 0 else "down"}" d="{wire(i)}" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" pathLength="100" stroke-dasharray="7 200" stroke-dashoffset="-45"/>' for i in range(5))
    d.css.append(".up{animation:up 1.5s linear infinite}@keyframes up{0%{stroke-dashoffset:7}50%,100%{stroke-dashoffset:-100}}.down{animation:down 1.5s linear infinite}@keyframes down{0%,50%{stroke-dashoffset:-100}100%{stroke-dashoffset:7}}"
                 ".fan{animation:fan .9s linear infinite}@keyframes fan{to{transform:rotate(360deg)}}")
    hx, hy = hub
    s += f'<rect x="{hx - 62}" y="{hy - 17}" width="124" height="34" rx="5" fill="#0d141b"/><rect x="{hx - 62}" y="{hy - 17}" width="124" height="34" rx="5" fill="none" stroke="#5b6d80" stroke-width="2"/>'
    s += "".join(f'<rect x="{hx - 52 + 13.5 * j}" y="{hy - 7}" width="9" height="9" rx="1.5" fill="#33445"/><circle cx="{hx - 47.5 + 13.5 * j}" cy="{hy + 8}" r="1.8" fill="#7fe0cf"/>'.replace("#33445", "#33445a") for j in range(8))
    out = None
    for i, (x, y) in enumerate(P):
        lead = i == 0
        x0, y0 = x - cw / 2, y - ch / 2
        # the rack it sits in, then the case
        s += f'<rect x="{x0 - 2}" y="{y0 + 4}" width="{cw + 12}" height="{ch + 8}" rx="5" fill="#0a1118" opacity=".55"/><rect x="{x0 - 6}" y="{y0 - 6}" width="{cw + 12}" height="{ch + 12}" rx="5" fill="#0d141b"/>'
        s += "".join(f'<circle cx="{a}" cy="{b}" r="1.8" fill="#6d8094"/>' for a in (x0 - 2.5, x0 + cw + 2.5) for b in (y0 - 2.5, y0 + ch + 2.5))
        s += f'<rect x="{x0}" y="{y0}" width="{cw}" height="{ch}" rx="3" fill="#c3cdd8"/><rect x="{x0 + 4}" y="{y0 + 27}" width="{cw - 8}" height="{ch - 54}" fill="#223140"/>'
        s += f'<rect x="{x0}" y="{y0}" width="{cw}" height="24" rx="3" fill="{"#ff6b4a" if lead else "#33475b"}"/>'
        s += d.txt(x0 + 9, y0 + 18, f"n{i + 1}", "b", 18, "#fff") + d.txt(x0 + cw - 9, y0 + 17, "leader" if lead else "follower", "r", 14.5, "#fff", "end")
        # inside: fans, processor, memory, and the disk with the log on it
        my = y0 + 27 + (ch - 54) / 2
        for f in (0, 1):
            fy = my + (-15 if f == 0 else 15)
            s += f'<g transform="translate({x0 + 20} {fy})"><circle r="13" fill="#101a24"/><g class="fan"><path d="M0 0Q3-11 9-8Q8-1 0 0Q11 3 8 9Q1 8 0 0Q-3 11-9 8Q-8 1 0 0Q-11-3-8-9Q-1-8 0 0" fill="#7d92a6"/></g><circle r="3" fill="#c3cdd8"/></g>'
        cx0, cs = x0 + 38, (32 if small else 40)
        s += f'<rect x="{cx0}" y="{my - cs / 2}" width="{cs}" height="{cs}" fill="#8b9db0"/><path d="{"".join(f"M{cx0 + 4 + q} {my - cs / 2 + 2}v{cs - 4}" for q in range(0, cs - 4, 5))}" stroke="#d6dee7" stroke-width="2"/>'
        s += "".join(f'<rect x="{cx0 + cs + 6 + 7 * q}" y="{my - 25}" width="4" height="50" fill="#3fae7c"/>' for q in range(2 if small else 4))
        dw, dh = (44, 44) if small else (56, 34)
        dx = x0 + cw - 8 - dw
        lid = f'<rect x="{dx}" y="{my - dh / 2}" width="{dw}" height="{dh}" rx="2" fill="#e9eef4"/>' + d.txt(dx + dw / 2, my + 5, "log", "b", 14, "#223140", "middle")
        if lead:
            pw = 40 if small else 52
            out = (dx + (dw - pw) / 2, my - pw * H / w / 2, pw)
            s += f'<rect x="{dx}" y="{my - dh / 2}" width="{dw}" height="{dh}" rx="2" fill="#2b1406"/><g class="x">{lid}</g>'
        else:
            s += lid
        # the front of the case: one light for each entry in the log
        gap = (cw - 16) / 5
        for k in range(5):
            bx = x0 + 8 + k * gap
            s += f'<rect x="{bx:.1f}" y="{y0 + ch - 22}" width="{gap - 5:.1f}" height="16" rx="2" fill="#223140"/><rect class="c{k}" style="animation-delay:{0 if lead else .5 + i * .05:.2f}s" x="{bx:.1f}" y="{y0 + ch - 22}" width="{gap - 5:.1f}" height="16" rx="2" fill="{"#ff6b4a" if lead else "#2fbf9b"}"/>'
    for k in range(5):
        o = 1 if k == 0 else 0
        d.css.append(f".c{k}{{animation:c{k} 7.5s steps(1) infinite}}@keyframes c{k}{{0%{{opacity:{o}}}{max(k * 16, 1)}%{{opacity:1}}96%{{opacity:{o}}}}}")
    return dict(svg=s, x=out[0], y=out[1], r=out[2] / w, crop=0, melt=(0, .4), show=(0, .3))


# ---------- the newest block header, all 640 bits, one square each ----------
def bits(d, st, small=False):
    b = "".join(f"{x:08b}" for x in st["block"][1])
    w, cols = (440, 20) if small else (W, 40)
    cw, ch = w / cols, H / (640 // cols)
    # version, previous block, merkle root, time, target, nonce
    field = lambda i: "#ff9e2c" if i < 32 else "#ff6b2c" if i < 288 else "#ffc56b" if i < 544 else "#ff3d6e" if i < 576 else "#fff1d0" if i < 608 else "#ff9e2c"
    s = f'<rect x="-10" y="-10" width="{w + 20}" height="{H + 20}" fill="#2b1406"/>'
    # the empty bit nearest the middle
    mid = lambda i: abs((i % cols + .5) * cw - w * .62) + abs((i // cols + .5) * ch - H * .45)
    pick = min((i for i, v in enumerate(b) if v == "0"), key=mid)
    group = {}
    for i, v in enumerate(b):
        group.setdefault(field(i) if v == "1" else "#4a2510", []).append(f"M{i % cols * cw + 1.5:.1f} {i // cols * ch + 1.5:.1f}h{cw - 3:.1f}v{ch - 3:.1f}h-{cw - 3:.1f}z")
    s += "".join(f'<path d="{"".join(v)}" fill="{k}"/>' for k, v in group.items())
    x, y = pick % cols * cw, pick // cols * ch
    pw = min(cw, ch * w / H) * .3
    ph = pw * H / w
    r = random.Random(8)
    stars = "".join(f'<circle cx="{x + 1.5 + r.random() * (cw - 3):.3f}" cy="{y + 1.5 + r.random() * (ch - 3):.3f}" r="{r.choice([.02, .03, .045])}" opacity="{r.uniform(.4, 1):.1f}"/>' for _ in range(70))
    s += f'<g class="y" opacity="0"><rect x="{x + 1.5:.2f}" y="{y + 1.5:.2f}" width="{cw - 3:.2f}" height="{ch - 3:.2f}" fill="#070b22"/><g fill="#fff">{stars}</g></g>'
    return dict(svg=s, x=x + (cw - pw) / 2, y=y + (ch - ph) / 2, r=pw / w, crop=0, melt=(0, .3), show=(.36, .5))


SCENES = [earth, town, carpark, phone, servers, bits]


REST = 2.1


def ease(v):
    v = max(0, min(1, v))
    return v ** 3 * (v * (6 * v - 15) + 10)


def clouds(d, st, fx, fy, w, at, pc):
    """The layer you fall through between space and the ground. The town appears while it is all white."""
    dark = st["dark"]
    d.defs.append('<radialGradient id="puff"><stop offset="0" stop-color="#fff"/><stop offset=".45" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'.replace("#fff", night("#ffffff", dark * .8)))
    haze = night("#f3f7ff", dark * .8)
    r, out = random.Random(21), ""
    for n, (a, b, size) in enumerate(((.16, .84, 1), (.3, .97, .7))):
        g = ""
        for k in range(11):
            t, far = math.tau * (k + r.random() * .7) / 11, r.uniform(60, 250)
            x, y = fx + math.cos(t) * far * 1.25, fy + math.sin(t) * far * .8
            g += "".join(f'<circle cx="{x + r.uniform(-50, 50):.0f}" cy="{y + r.uniform(-18, 18):.0f}" r="{r.uniform(26, 60) * size:.0f}"/>' for _ in range(5))
        z = "".join(f"{pc(at(a + (b - a) * q / 10))}{{transform:scale({.35 * math.exp(q / 10 * 2.7):.3f})}}" for q in range(11))
        d.css.append(f"@keyframes cz{n}{{0%{{transform:scale(.35)}}{z}}}@keyframes co{n}{{0%,{pc(at(a))}{{opacity:0}}{pc(at(a + .22))},{pc(at(b - .2))}{{opacity:1}}{pc(at(b))},100%{{opacity:0}}}}"
                     f".cz{n}{{transform-origin:{fx:.1f}px {fy:.1f}px;animation:cz{n} {st['loop']}s linear infinite}}.co{n}{{animation:co{n} {st['loop']}s linear infinite}}")
        out += f'<g class="co{n}" opacity="0"><g class="cz{n}" fill="url(#puff)">{g}</g></g>'
        if n == 0:
            d.css.append(f"@keyframes hz{{0%,{pc(at(.36))}{{opacity:0}}{pc(at(.57))},{pc(at(.63))}{{opacity:1}}{pc(at(.86))},100%{{opacity:0}}}}.hz{{animation:hz {st['loop']}s linear infinite}}")
            out += f'<rect class="hz" opacity="0" width="{w}" height="{H}" fill="{haze}"/>'
    return out


def bitcoin_line(st):
    n, _, newest = st["block"]
    return f"Bitcoin, straight from the raw bytes. These 640 bits are the header of block {n:,}, " + ("the latest when this was drawn." if newest else "the 2024 halving.")


def hero(st, small=False):
    w, bar = (440, 136) if small else (W, 76)
    lines = [p["hero"].format(**st["facts"]) if p["hero"] else bitcoin_line(st) for p in PROJECTS]
    d = Doc(w, H + bar, "Six projects in one zoom", "An endless zoom, always looking straight down, from Earth to a single bit and back out to Earth. " + " ".join(f"{p['name']}: {t}" for p, t in zip(PROJECTS, lines)))
    sc = [f(d, st, small) for f in SCENES]
    d.defs.append(f'<clipPath id="v"><rect width="{w}" height="{H}"/></clipPath>')
    # rest on each scene for the same time, then fall at about the same speed however far it is
    fall = [1.3 + .45 * -math.log(a["r"]) for a in sc]
    start = [sum(fall[:i]) + REST * i for i in range(N + 1)]
    loop = round(start[N], 3)
    st = dict(st, loop=loop)
    pc = lambda t: f"{100 * t / loop:.3f}%"
    when = lambda i, v: start[i] + REST + v * fall[i]        # v runs from 0 to 1 over the fall out of scene i
    anim = lambda name: f"animation:{name} {loop}s linear infinite"
    origin = []
    for i, a in enumerate(sc):
        j, r = (i + 1) % N, a["r"]
        fx, fy = (a["x"] - a["crop"] + r * sc[j]["crop"]) / (1 - r), a["y"] / (1 - r)
        origin.append((fx, fy))
        D, K = REST + fall[i], 34
        ts = [REST * k / 4 for k in range(4)] + [REST + fall[i] * k / K for k in range(K + 1)]
        steps = [(start[i] + t, math.exp((.03 * t / D + (1 - .03 / -math.log(r) * 1) * ease((t - REST) / fall[i]) * -math.log(r)))) for t in ts]
        steps[-1] = (steps[-1][0], 1 / r)
        d.css.append(f"@keyframes o{i}{{0%{{transform:scale(1)}}{''.join(f'{pc(t)}{{transform:scale({z:.4f})}}' for t, z in steps)}}}"
                     f"@keyframes n{j}{{{''.join(f'{pc(t)}{{transform:scale({z * r:.6f})}}' for t, z in steps)}{'' if j == 0 else '100%{transform:scale(1)}'}}}"
                     f".o{i}{{transform-origin:{fx:.4f}px {fy:.4f}px;{anim(f'o{i}')}}}.n{j}{{transform-origin:{fx:.4f}px {fy:.4f}px;{anim(f'n{j}')}}}")
        if a["melt"]:
            t0, t1 = (pc(when(i, v)) for v in a["melt"])
            d.css.append(f"@keyframes x{i}{{0%,{t0}{{opacity:1}}{t1},100%{{opacity:0}}}}@keyframes y{i}{{0%,{t0}{{opacity:0}}{t1},100%{{opacity:1}}}}.a{i} .x{{{anim(f'x{i}')}}}.a{i} .y{{{anim(f'y{i}')}}}")
    for k in range(N + 1):
        end = start[k + 1] if k < N else loop
        if k == 0:
            v = f"0%,{pc(end - .01)}{{opacity:1}}{pc(end)},100%{{opacity:0}}"
        else:
            f0, f1 = (when(k - 1, q) for q in sc[k - 1]["show"]) if sc[k - 1]["show"] else (start[k - 1], start[k - 1] + .01)
            v = f"0%,{pc(f0)}{{opacity:0}}{pc(f1)},{pc(end - .01)}{{opacity:1}}" + ("" if k >= N - 1 else f"{pc(end)},100%{{opacity:0}}")
        d.css.append(f"@keyframes v{k}{{{v}}}.v{k}{{{anim(f'v{k}')}}}")
    at = lambda i: f'<g transform="translate({-sc[i]["crop"]} 0)">{sc[i]["svg"]}</g>' if sc[i]["crop"] else sc[i]["svg"]
    d.add('<g clip-path="url(#v)">')
    for i in range(N):
        inner = f'<g class="o{i} a{i}">{at(i)}</g>'
        d.add(f'<g class="v0">{inner}</g>' if i == 0 else f'<g class="v{i}" opacity="0"><g class="n{i}">{inner}</g></g>')
    d.add(f'<g class="v{N}" opacity="0"><g class="n0">{at(0)}</g></g>')
    d.add(clouds(d, st, *origin[0], w, lambda v: when(0, v), pc) + "</g>")
    d.add(f'<rect y="{H}" width="{w}" height="{bar}" fill="{BAR}"/>')
    for i, p in enumerate(PROJECTS):
        t0, t1 = when(i - 1, .7) if i else when(N - 1, .7) - loop, when(i, .25)
        v = (f"0%,{pc(t1)}{{opacity:1}}{pc(t1 + .25)},{pc(loop + t0)}{{opacity:0}}{pc(loop + t0 + .25)},100%{{opacity:1}}" if i == 0 else
             f"0%,{pc(t0)}{{opacity:0}}{pc(t0 + .25)},{pc(t1)}{{opacity:1}}{pc(t1 + .25)},100%{{opacity:0}}")
        d.css.append(f"@keyframes k{i}{{{v}}}.k{i}{{animation:k{i} {loop}s linear infinite}}")
        hide = "" if i == 0 else ' opacity="0"'
        d.add(f'<g class="k{i}"{hide}>')
        if small:
            d.text(20, H + 38, p["name"], "b", 27)
            for k, t in enumerate(wrap(lines[i], "r", 18, 402)):
                d.text(20, H + 66 + k * 23, t, "r", 18, "#d8d5ea")
        else:
            d.text(24, H + 46, p["name"], "b", 25)
            for k, t in enumerate(wrap(lines[i], "r", 15, 462)):
                d.text(236, H + 33 + k * 21, t, "r", 15, "#d8d5ea")
            d.text(w - 24, H + 33, p["scale"], "b", 15, "#fff", "end")
        x, y = (w - 24 - (N - 1 - i) * 17, H + (30 if small else 50))
        d.add(f'</g><circle cx="{x}" cy="{y}" r="3" fill="#5a566f"/><circle class="k{i}" cx="{x}" cy="{y}" r="4.5" fill="#ff6b4a"{hide}/>')
    return d


CROP = {"earth": (.36, 170, 0), "town": (.75, 85, 205), "carpark": (.5, 372, 90), "phone": (.4, 0, 0), "servers": (.4, 0, 0), "bits": (.55, 400, 110)}
CROP_S = {"earth": (.5, 0, 56), "town": (.8, 60, 262), "carpark": (.46, 352, 130), "phone": (.5, 0, 66), "servers": (.5, 0, 10), "bits": (.5, 0, 150)}


def tile(i, st, small=False):
    """One project, still, but with its own small movement. Links to the repo."""
    p = PROJECTS[i]
    w, h = (220, 218) if small else (420, 176)
    when = st["updated"][i]
    d = Doc(w, h, p["name"], f"{p['name']}. {p['tile']} {p['tech']}. {when}")
    z, ox, oy = (CROP_S if small else CROP)[p["key"]]
    vw, vh = (w, 132) if small else (176, h)
    d.defs.append(f'<clipPath id="v"><rect width="{vw}" height="{vh}"/></clipPath>')
    # bigger than its box by a pixel, so neighbours meet without a hairline
    d.add(f'<rect x="-1" y="-1" width="{w + 2}" height="{h + 2}" fill="{BAR}"/><g clip-path="url(#v)"><g transform="scale({z}) translate({-ox} {-oy})">{SCENES[i](d, st, small or p["key"] in ("phone", "servers"))["svg"]}</g></g>')
    if small:
        d.text(14, 160, p["name"], "b", 20)
        for k, t in enumerate(wrap(p["short"], "r", 16, w - 24)):
            d.text(14, 182 + k * 20, t, "r", 16, "#d8d5ea")
    else:
        d.text(196, 44, p["name"], "b", 22)
        for k, t in enumerate(wrap(p["tile"], "r", 15, w - 196 - 16)):
            d.text(196, 70 + k * 20, t, "r", 15, "#d8d5ea")
        d.text(196, 150, when, "r", 13.5, "#9f9ab8")
    return d


def draw(st, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for small in (False, True):
        v = "phone" if small else "wide"
        (out / f"hero-{v}.svg").write_text(hero(st, small).render(), encoding="utf8")
        for i, p in enumerate(PROJECTS):
            (out / f"{p['key']}-{v}.svg").write_text(tile(i, st, small).render(), encoding="utf8")
