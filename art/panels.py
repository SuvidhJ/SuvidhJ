"""The three panels under the zoom: what I build with, what I did lately, and the past year as one lap round the sun."""
import json
import math
import random
from datetime import date

from draw import BAR
from svg import DATA, Doc, width, wrap

ICONS = json.loads((DATA / "icons.json").read_text())      # Simple Icons, CC0
ICONS |= {
    "sql": "M12 1C6.5 1 2 2.8 2 5v14c0 2.200 4.500 4 10 4s10-1.800 10-4V5c0-2.200-4.500-4-10-4zm0 2c4.700 0 8 1.400 8 2s-3.300 2-8 2-8-1.400-8-2 3.300-2 8-2zM4 7.700C5.800 8.500 8.700 9 12 9s6.200-.5 8-1.300V12c0 .6-3.300 2-8 2s-8-1.400-8-2zm0 7C5.800 15.500 8.700 16 12 16s6.200-.5 8-1.300V19c0 .6-3.300 2-8 2s-8-1.400-8-2z",
    "grpc": "M15 3l7 5.500-7 5.500v-4H2V7h13zM9 21l-7-5.500L9 10v4h13v3H9z",
    "lightgbm": "M10 1h4v6h-1v3h7v5h1v6h-6v-6h1v-2H8v2h1v6H3v-6h1v-5h7V7h-1z",
}
# name: icon, colour, and what gives it away in a repo: a package it asks for, a #kind of file, or a =language
TOOLS = {
    "TypeScript": ("typescript", "#5b9bf0", "=TypeScript"), "Python": ("python", "#ffd45e", "=Python"), "Go": ("go", "#4fd0ee", "=Go"),
    "SQL": ("sql", "#ff9d7a", "#sql pg psycopg psycopg2 psycopg2-binary duckdb sqlalchemy =PLpgSQL"),
    "JavaScript": ("javascript", "#f7df1e", "=JavaScript"), "C": ("c", "#a9bccf", "=C"), "C++": ("cplusplus", "#7fa8f0", "=C++"), "Rust": ("rust", "#f0a07c", "=Rust"),
    "Express": ("express", "#fff", "express"), "FastAPI": ("fastapi", "#2fd3b5", "fastapi"), "gRPC": ("grpc", "#5fc7cf", "google.golang.org/grpc grpcio @grpc/grpc-js"),
    "PostgreSQL": ("postgresql", "#8fb4f5", "pg psycopg psycopg2 psycopg2-binary asyncpg postgres"),
    "Node.js": ("nodedotjs", "#7cc46a", "express pg ws @types/node tsx"), "MCP": ("modelcontextprotocol", "#fff", "@modelcontextprotocol/server @modelcontextprotocol/sdk @modelcontextprotocol/client mcp fastmcp"),
    "Flask": ("flask", "#c9d6e2", "flask"), "Socket.IO": ("socketdotio", "#fff", "socket.io python-socketio"),
    "React": ("react", "#61dafb", "react"), "Vite": ("vite", "#b58cff", "vite"), "Tailwind CSS": ("tailwindcss", "#38bdf8", "tailwindcss"), "Next.js": ("nextdotjs", "#fff", "next"),
    "Three.js": ("threedotjs", "#fff", "three"), "Vue": ("vuedotjs", "#5fd39a", "vue"), "Svelte": ("svelte", "#ff7a4d", "svelte"),
    "NumPy": ("numpy", "#6fb6f2", "numpy"), "pandas": ("pandas", "#c9b8ff", "pandas"), "scikit-learn": ("scikitlearn", "#ffa64d", "scikit-learn"), "PyTorch": ("pytorch", "#ff7a5c", "torch"),
    "SciPy": ("scipy", "#8fc0ff", "scipy"), "LightGBM": ("lightgbm", "#8fdc7c", "lightgbm"), "TensorFlow": ("tensorflow", "#ffa64d", "tensorflow"),
    "Docker": ("docker", "#4aa8ff", "#docker"), "GitHub Actions": ("githubactions", "#7db4ff", "#actions"), "Kubernetes": ("kubernetes", "#8fabff", "#helm @kubernetes/client-node kubernetes k8s.io/client-go"), "Terraform": ("terraform", "#a98bff", "#terraform"),
    "Redis": ("redis", "#ff6b5e", "redis ioredis rq"), "DuckDB": ("duckdb", "#fff000", "duckdb"), "MongoDB": ("mongodb", "#6fd08c", "mongodb mongoose pymongo"), "Prisma": ("prisma", "#fff", "prisma"), "SQLAlchemy": ("sqlalchemy", "#ff8a7a", "sqlalchemy"),
}
# Two lines run down the map, languages and backends. The other four cross them, each where its own language stops.
DOWN = [("Languages", "#ffc04d", ["JavaScript", "C", "C++", "Rust"]), ("Backends", "#ff6b4a", ["Node.js", "MCP", "Flask", "Socket.IO"])]
ACROSS = [
    ("Web", "#4d9bff", "TypeScript", "Express", ["React", "Vite", "Tailwind CSS", "Next.js", "Three.js", "Vue", "Svelte"]),
    ("Data and ML", "#2fbf9b", "Python", "FastAPI", ["NumPy", "pandas", "SciPy", "scikit-learn", "PyTorch", "LightGBM", "TensorFlow"]),
    ("Infrastructure", "#a98bff", "Go", "gRPC", ["GitHub Actions", "Docker", "Kubernetes", "Terraform"]),
    ("Databases", "#f472b6", "SQL", "PostgreSQL", ["Redis", "DuckDB", "SQLAlchemy", "MongoDB", "Prisma"]),
]


def tally(usage):
    """How many repos use each tool."""
    def has(found, langs, marks):
        return any(m[1:] in langs if m[0] == "=" else m in found for m in marks.split())
    return {name: sum(has(f, l, t[2]) for f, l in usage) for name, t in TOOLS.items()}


def plan(count, small=False):
    """Which station goes where: {(column, row): name}. The most used come first, and unused ones close."""
    last = 4 if small else 6
    pick = lambda names, n: sorted((x for x in names if count[x]), key=lambda x: -count[x])[:n]
    at = {}
    for r, (_, _, lang, back, more) in enumerate(ACROSS, 1):
        at[1, r], at[3, r] = lang, back
        for x, name in zip([0, 2, 4] if small else [0, 2, 4, 5, 6], pick(more, last - 1)):
            at[x, r] = name
    for x, name in zip([4] if small else [4, 5, 6], pick(DOWN[1][2], 3)):
        at[x, 0] = name
    for x, name in zip([2, 3, 4], pick(DOWN[0][2], 3)):
        at[x, 5] = name
    return at


def described(count):
    at = plan(count)
    row = lambda r: ", ".join(at[k] for k in sorted(at) if k[1] == r)
    return " ".join(f"{name}: {row(r)}." for r, (name, *_) in enumerate(ACROSS, 1)) + f" Also {row(5)}, {row(0)}."


def metro(count, repos, small=False):
    w = 440 if small else 840
    x0, px, y0, py = (40, 78, 64, 130) if small else (162, 98, 48, 82)
    at = plan(count, small)
    X, Y = lambda c: x0 + c * px, lambda r: y0 + r * py
    h = Y(5) + (88 if small else 66)
    d = Doc(w, h, "What I build with, as a metro map", f"{described(count)} Counted from my {repos} public repos and the projects I've sent PRs to.")
    d.add(f'<rect x="-1" y="-1" width="{w + 2}" height="{h + 2}" fill="{BAR}"/>')
    end = lambda r: max(c for c, q in at if q == r)
    b = 26                                   # how wide the bends are
    lines = [(col, [(26 if not small else 20, Y(r)), (X(end(r)), Y(r))]) for r, (_, col, *_) in enumerate(ACROSS, 1)]
    lines.append((DOWN[0][1], [(X(1), Y(0) + (6 if small else 14)), (X(1), Y(5) - b), (X(1) + b, Y(5)), (X(end(5)), Y(5))]))
    lines.append((DOWN[1][1], [(X(end(0)), Y(0)), (X(3) + b, Y(0)), (X(3), Y(0) + b), (X(3), Y(4))]))
    for i, (col, pts) in enumerate(lines):
        path = "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts)
        long = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
        train, t = 30, long / 55 + 3
        d.add(f'<path d="{path}" fill="none" stroke="{col}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>'
              f'<path d="{path}" fill="none" stroke="#fff" stroke-width="5" stroke-linejoin="round" stroke-dasharray="{train} {long + 60:.0f}" stroke-dashoffset="0" style="animation:t{i} {t:.1f}s cubic-bezier(.45,0,.55,1) {-t * i / 6:.1f}s infinite alternate"/>')
        d.css.append(f"@keyframes t{i}{{0%,6%{{stroke-dashoffset:0}}94%,100%{{stroke-dashoffset:{train - long:.0f}}}}}")

    def sign(x, y, name, col):
        size = 13.5
        wide = width(name, "b", size) + 20
        d.add(f'<rect x="{x:.1f}" y="{y - 13}" width="{wide:.1f}" height="26" rx="5" fill="{col}"/>')
        d.text(x + 10, y + 5, name, "b", size, "#111019")
    for r, (name, col, *_) in enumerate(ACROSS, 1):
        sign(X(1) + 14 if small else 14, Y(r) - (42 if small else 0), name, col)
    sign(X(1) - 42, Y(0) + (6 if small else 10), "Languages", DOWN[0][1])
    sign(X(3) - 34, Y(0) - 34 if small else Y(0) - 24, "Backends", DOWN[1][1])
    for (c, r), name in at.items():
        icon, tint, _ = TOOLS[name]
        x, y, change = X(c), Y(r), c in (1, 3) and 0 < r < 5
        R = 19 if change else 16
        line = "#fff" if change else ACROSS[r - 1][1] if 0 < r < 5 else DOWN[r == 0][1]
        d.add(f'<circle cx="{x}" cy="{y}" r="{R}" fill="#1c1a28" stroke="{line}" stroke-width="{4 if change else 3.5}"/><path transform="translate({x - 9.6} {y - 9.6}) scale(.8)" d="{ICONS[icon]}" fill="{tint}"/>')
        # names sit to the right of the lines that run down
        tx, room = x + (8 if small else 9), min(px - (12 if small else 20), w - x - 16)
        size = 13.5
        words = [name]
        if width(name, "b", size) > room and " " in name:
            words = name.split(" ", 1)
        while max(width(t, "b", size) for t in words) > room:
            size -= .25
        ty = y + R + 15
        for k, t in enumerate(words):
            d.text(tx, ty + k * 14, t, "b", size)
        d.text(tx, ty + len(words) * 14 + 1, f"{count[name]} repo{'s' * (count[name] != 1)}", "r", 12, "#a7a2bf")
    note = f"Counted from my {repos} public repos and the projects I've sent PRs to."
    if small:
        d.text(16, h - 16, note, "r", 12.5, "#a7a2bf")
    else:
        for k, t in enumerate(wrap(note, "r", 13.5, 190)):
            d.text(16, Y(0) - 14 + k * 18, t, "r", 13.5, "#a7a2bf")
    return d


GLYPH = {
    "open": ("#3fb950", '<path d="M-5-3.500V6M5 6V0q0-4-4-4h-2" fill="none" stroke-width="2"/><path d="M2-7.500L-2-4l4 3.500z" stroke="none" fill="#fff"/><circle cx="-5" cy="-5.500" r="2.200"/><circle cx="-5" cy="7" r="2.200"/><circle cx="5" cy="7" r="2.200"/>'),
    "merged": ("#a371f7", '<path d="M-5-3.500V6M-5-3q1 6 8 6" fill="none" stroke-width="2"/><circle cx="-5" cy="-5.500" r="2.200"/><circle cx="-5" cy="7" r="2.200"/><circle cx="5.500" cy="3" r="2.200"/>'),
    "push": ("#ff6b4a", '<path d="M-10 0h6M4 0h6" stroke-width="2"/><circle r="4" fill="none" stroke-width="2"/>'),
}


def ago(when, now):
    days = (now.date() - when.date()).days
    return "today" if days < 1 else "yesterday" if days == 1 else f"{days} days ago" if days < 14 else f"{days // 7} weeks ago" if days < 60 else f"{days // 30} months ago"


def row(it, i, n, now, small=False):
    """One thing I did. Rows stack with no gap, so the line on the left runs through all of them."""
    w = 440 if small else 840
    size, sub, limit = (18, 15.5, 366) if small else (16.5, 14, 590)
    lines = wrap(it["title"], "b", size, limit)
    more = wrap(it["sub"], "r", sub, limit)
    when = ago(it["when"], now)
    h = 34 + len(lines) * (size + 5) + len(more) * (sub + 5) + (sub + 6 if small else 0)
    d = Doc(w, round(h), it["title"], f"{it['title']}. {it['sub']}. {when}")
    h = round(h)
    cx = 36 if small else 42
    color, glyph = GLYPH[it["kind"]]
    d.add(f'<rect x="-1" y="-1" width="{w + 2}" height="{h + 2}" fill="{BAR}"/><path d="M{cx} {-1 if i else 34}V{h + 1 if i < n - 1 else 34}" stroke="#35324a" stroke-width="2"/>')
    if i == 0:
        d.css.append(".now{transform-origin:%dpx 34px;animation:now 2.6s ease-out infinite}@keyframes now{from{transform:scale(1);opacity:.7}to{transform:scale(1.9);opacity:0}}" % cx)
        d.add(f'<circle class="now" cx="{cx}" cy="34" r="16" fill="{color}"/>')
    d.add(f'<circle cx="{cx}" cy="34" r="16" fill="{color}"/><g transform="translate({cx} 34)" stroke="#fff" fill="#fff">{glyph}</g>')
    x, y = cx + (30 if small else 34), 17 + size * .85
    for t in lines:
        d.text(x, y, t, "b", size)
        y += size + 5
    y -= 1
    for t in more:
        d.text(x, y, t, "r", sub, "#bdb8d4")
        y += sub + 5
    if small:
        d.text(x, y + 1, when, "r", sub, "#928dab")
    else:
        d.text(w - 24, 17 + size * .85, when, "r", 14, "#928dab", "end")
    return d


def year(weeks, total, today, small=False):
    """weeks: [(first day, contributions)], oldest first. Drawn as Earth's last lap, seen from above the north pole."""
    w, h = (440, 600) if small else (840, 420)
    cx, cy, R, base, reach = (220, 212, 112, 130, 66) if small else (216, 210, 112, 130, 66)
    days = sum(n for _, _, n in weeks)
    best = max(weeks, key=lambda k: k[1])
    pretty = lambda x: f"{x.day} {x:%b}"
    d = Doc(w, h, "My past year on GitHub", f"{total} contributions in the last year on {days} days. Busiest week: {pretty(best[0])}, with {best[1]}. Drawn as one lap of the Earth round the sun, one bar for each week.")
    d.add(f'<rect x="-1" y="-1" width="{w + 2}" height="{h + 2}" fill="#070b22"/>')
    r = random.Random(5)
    d.add('<g fill="#fff">' + "".join(f'<circle cx="{r.uniform(0, w):.0f}" cy="{r.uniform(0, h):.0f}" r="{r.choice([.6, .8, 1.1])}" opacity="{r.uniform(.2, .7):.1f}"/>' for _ in range(w * h // 5200)) + "</g>")
    now = math.tau * (today.timetuple().tm_yday - 1) / 365.25      # January at the top, turning anticlockwise as the Earth does
    n = len(weeks)
    ang = lambda back: now - math.tau * back / n
    at = lambda a, q: (cx - q * math.sin(a), cy - q * math.cos(a))
    d.defs.append('<radialGradient id="sun"><stop offset="0" stop-color="#fff3c4"/><stop offset=".22" stop-color="#ffc04d"/><stop offset=".3" stop-color="#ff9e2c" stop-opacity=".5"/><stop offset="1" stop-color="#ff9e2c" stop-opacity="0"/></radialGradient>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="82" fill="url(#sun)"/><circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#5b6bb5" stroke-width="1.5"/>')
    # months sit inside the orbit, where the Earth was at the time
    y, m = today.year, today.month
    for _ in range(12):
        mid = date(y, m, 15)
        if mid > today:
            mid = date(y, m, 1)
        a = ang((today - mid).days / 7)
        x, yy = at(a, R - 17)
        d.text(x, yy + 4.500, f"{mid:%b}", "r", 14 if small else 12.5, "#a9b2dc", "middle")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    lap = 11
    for i, (first, c, _) in enumerate(weeks):
        a = ang(n - 1 - i)
        ln = max(4, reach * c / best[1]) if c else 0
        turn = f'transform="translate({cx} {cy}) rotate({-math.degrees(a):.2f})"'
        if not c:
            d.add(f'<circle {turn} cy="{-base - 1.5}" r="1.500" fill="#4a4f7d"/>')
            continue
        fill = "#ffd45e" if (first, c) == best[:2] else "#ff6b4a"
        d.add(f'<g {turn}><path class="b" style="--f:{fill};animation-delay:{lap * i / n - lap:.2f}s" d="M-4.500 {-base}V{-base - ln + min(4, ln):.1f}q0-{min(4, ln):.1f} 4-{min(4, ln):.1f}h1q4 0 4 {min(4, ln):.1f}V{-base}z" fill="{fill}"/></g>')
    d.css.append(f".b{{animation:b {lap}s ease-out infinite}}@keyframes b{{0%{{fill:#fff}}9%,100%{{fill:var(--f)}}}}"
                 f".c{{transform-origin:{cx}px {cy}px;animation:c {lap}s linear infinite}}@keyframes c{{from{{transform:rotate(0)}}to{{transform:rotate(-360deg)}}}}")
    ex, ey = at(now, R)
    # a light goes round once more, then the Earth itself, with its day side to the sun
    d.add(f'<g class="c"><circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="#fff"/><circle cx="{ex:.1f}" cy="{ey:.1f}" r="9" fill="#fff" opacity=".25"/></g>')
    d.add(f'<g transform="translate({ex:.1f} {ey:.1f}) rotate({-math.degrees(now):.1f})"><circle r="15" fill="#7fb0ff" opacity=".25"/><circle r="11.500" fill="#2f6bff"/><path d="M-6 2q3-5 7-2t5 4q-4 5-8 3z" fill="#f2dfb8"/><path d="M-11.500 0a11.500 11.500 0 0 1 23 0z" fill="#050a2e" opacity=".62"/></g>')
    facts = [("Busiest week", f"{best[1]}, from {pretty(best[0])}", "#ffd45e"), ("Active days", str(days), None)]
    if small:
        d.text(24, 478, f"{total:,}", "b", 52)
        for k, t in enumerate(("contributions", "in the last year")):
            d.text(24 + width(f"{total:,}", "b", 52) + 14, 457 + k * 21, t, "r", 17, "#d8d5ea")
        y = 516
        for a, b, c in facts:
            if c:
                d.add(f'<circle cx="{34 + width(a, "r", 17)}" cy="{y - 5}" r="5" fill="{c}"/>')
            d.text(24, y, a, "r", 17, "#a9b2dc")
            d.text(w - 24, y, b, "b", 17, "#fff", "end")
            y += 28
        d.text(24, y + 6, "Each bar is a week. The Earth is where it is today.", "r", 15.5, "#a9b2dc")
    else:
        x = 474
        d.text(x - 3, 150, f"{total:,}", "b", 76)
        d.text(x, 182, "contributions in the last year", "r", 18, "#d8d5ea")
        y = 232
        for a, b, c in facts:
            if c:
                d.add(f'<circle cx="{x + 11 + width(a, "r", 15.5)}" cy="{y - 5}" r="5" fill="{c}"/>')
            d.text(x, y, a, "r", 15.5, "#a9b2dc")
            d.text(x + 122, y, b, "b", 15.5)
            y += 28
        for k, t in enumerate(wrap("My year as one trip round the sun. Each bar is a week, and the Earth is where it really is today.", "r", 14.5, 320)):
            d.text(x, y + 22 + k * 21, t, "r", 14.5, "#a9b2dc")
    return d
