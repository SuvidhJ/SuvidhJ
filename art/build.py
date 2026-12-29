"""Draw the profile. `python art/build.py <folder>` writes the pictures there and refreshes the activity links in README.md."""
import re
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import draw
import live
import panels

README = Path(__file__).parent.parent / "README.md"
RAW = f"https://raw.githubusercontent.com/{live.USER}/{live.USER}/live"
ROWS = 5


def tidy(s):
    """A pull request title as plain words: no backticks, no "feat:" in front."""
    s = re.sub(r"^\w+(\([^)]*\))?!?:\s+", "", s.replace("`", "")).strip().rstrip(".")
    return s[:1].upper() + s[1:]


def activity(repos, prs):
    own = {p["repo"]: p["tile"] for p in draw.PROJECTS}
    out = []
    for r in repos:
        n = ((r["defaultBranchRef"] or {}).get("target") or {}).get("history", {}).get("totalCount", 0)
        if r["description"] and r["name"] != live.USER:
            out.append(dict(kind="push", title=r["name"], sub=(f"{n} commit{'s' * (n > 1)} in the last month. " if n else "") + f"{own.get(r['name'], r['description']).rstrip('.')}.",
                            when=live.day(r["pushedAt"]), url=f"https://github.com/{live.USER}/{r['name']}", alt=f"Work on {r['name']}"))
    for p in prs:
        if p["state"] == "CLOSED" or re.match(r"backport", p["title"], re.I):
            continue
        merged = p["state"] == "MERGED"
        where, state = f"{p['repository']['name']} #{p['number']}", "merged" if merged else "still in review"
        out.append(dict(kind="merged" if merged else "open", title=tidy(p["title"]), sub=f"My PR to {where}, {state}", when=live.day(p["mergedAt"] or p["createdAt"]),
                        url=p["url"], alt=f"{tidy(p['title'])}. My PR to {where}, {state}"))
    return sorted(out, key=lambda a: a["when"], reverse=True)[:ROWS]


def picture(name, alt, width="100%"):
    return (f'<picture><source media="(max-width: 600px)" srcset="{RAW}/{name}-phone.svg"><img src="{RAW}/{name}-wide.svg" width="{width}" align="top" alt="{escape(alt)}"></picture>')


def main(out, t=None):
    out = Path(out)
    repos, prs, (total, weeks) = live.github()
    pushed = {r["name"]: r["pushedAt"] for r in repos}
    t = t or datetime.now(timezone.utc)
    here = t.astimezone(live.IST)
    sun = live.sun(t)
    stamp = lambda p: max((pushed[r] for r in (p["repo"], *p.get("also", ())) if r in pushed), default=None)
    show = lambda d: f"{d.day} {d:%b}" + ("" if d.year == here.year else f" {d.year}")
    lang = {r["name"]: r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"]}
    count = panels.tally(live.usage(repos, prs))
    draw.draw(dict(sun=sun, dark=draw.darkness(sun), block=live.block(), facts=live.facts(), clock=f"{here:%H:%M}",
                   updated=[", ".join(filter(None, (lang.get(p["repo"]), (s := stamp(p)) and f"updated {show(live.day(s))}"))) for p in draw.PROJECTS]), out)
    done = activity(repos, prs)
    for small, v in ((False, "wide"), (True, "phone")):
        for i, a in enumerate(done):
            (out / f"activity{i + 1}-{v}.svg").write_text(panels.row(a, i, len(done), here, small).render(), encoding="utf8")
        (out / f"stack-{v}.svg").write_text(panels.metro(count, len(repos), small).render(), encoding="utf8")
        (out / f"year-{v}.svg").write_text(panels.year(weeks, total, here.date(), small).render(), encoding="utf8")
    links = "".join(f'<a href="{a["url"]}">{picture(f"activity{i + 1}", a["alt"])}</a>' for i, a in enumerate(done))
    old = new = README.read_text(encoding="utf8")
    for name, text in (("stack", picture("stack", panels.described(count))), ("activity", links)):
        new = re.sub(f"(<!-- {name} -->).*?(<!-- /{name} -->)", lambda m: f"{m[1]}\n{text}\n{m[2]}", new, flags=re.S)
    if new != old:
        README.write_text(new, encoding="utf8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "live")
