"""A small SVG writer. It embeds only the letters each drawing uses, because GitHub blocks outside fonts."""
import base64
import io
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

DATA = Path(__file__).parent / "data"
FONTS = {"r": (400, DATA / "schibsted-grotesk-400.woff2"), "b": (700, DATA / "schibsted-grotesk-700.woff2")}
_cache = {}


def _font(k):
    if k not in _cache:
        _cache[k] = TTFont(FONTS[k][1])
    return _cache[k]


def width(s, k, size):
    f = _font(k)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] if ord(c) in cmap else upm * .55 for c in s) * size / upm


def wrap(s, k, size, limit):
    """Break into as few lines as fit, then even them out so no line ends up with a single word."""
    best = _wrap(s, k, size, limit)
    while limit > 60:
        limit -= 6
        t = _wrap(s, k, size, limit)
        if len(t) > len(best) or max(width(x, k, size) for x in t) > limit:
            break
        best = t
    return best


def _wrap(s, k, size, limit):
    lines, line = [], ""
    for w in s.split():
        if line and width(f"{line} {w}", k, size) > limit:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return lines + [line]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Doc:
    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.body, self.defs, self.css, self.used = [], [], [], {k: set() for k in FONTS}

    def add(self, *s):
        self.body.extend(s)

    def txt(self, x, y, s, f="r", size=14, fill="#fff", anchor="start"):
        self.used[f].update(s)
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        return f'<text x="{x:.1f}" y="{y:.1f}" font-family="SG,system-ui,sans-serif" font-weight="{FONTS[f][0]}" font-size="{size}" fill="{fill}"{a}>{esc(s)}</text>'

    def text(self, *a, **k):
        self.add(self.txt(*a, **k))

    def _faces(self):
        out = ""
        for k, (weight, path) in FONTS.items():
            if not self.used[k]:
                continue
            o = subset.Options()
            o.flavor, o.layout_features = "woff2", ["kern", "liga"]
            f = TTFont(path, recalcTimestamp=False)
            s = subset.Subsetter(o)
            s.populate(text="".join(sorted(self.used[k])) + " ")
            s.subset(f)
            b = io.BytesIO()
            f.flavor = "woff2"
            f.save(b)
            out += f"@font-face{{font-family:SG;font-weight:{weight};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}"
        return out

    def render(self, freeze=None):
        """freeze=t holds every animation t seconds in, so a still can be checked."""
        css = "".join(self.css)
        css += ("@media (prefers-reduced-motion:reduce){*{animation:none!important}}" if freeze is None
                else f"*{{animation-delay:-{freeze}s!important;animation-play-state:paused!important}}")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc><style>{self._faces()}{css}</style>'
                f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n')
