"""Everything on the page that changes: recent work from GitHub, the newest Bitcoin block, and where the sun is."""
import hashlib
import json
import math
import os
import re
import subprocess
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

USER = "SuvidhJ"
IST = timezone(timedelta(hours=5, minutes=30))
DATA = Path(__file__).parent / "data"
_token = None
QUERY = """query($since:GitTimestamp!){user(login:"%s"){
repositories(first:60,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{name description pushedAt primaryLanguage{name} languages(first:20){edges{size node{name}}} defaultBranchRef{target{... on Commit{history(since:$since){totalCount}}}}}}
contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}
search(query:"author:%s type:pr sort:created-desc",type:ISSUE,first:60){nodes{... on PullRequest{number title url state createdAt mergedAt repository{name stargazerCount primaryLanguage{name} owner{login}}}}}}""" % (USER, USER)


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-readme"}), timeout=20) as r:
        return r.read().decode().strip()


def token():
    global _token
    _token = _token or os.environ.get("GITHUB_TOKEN") or subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    return _token


def rest(path, raw=False):
    """Read from the GitHub API. None if it is not there."""
    req = urllib.request.Request(f"https://api.github.com/{path}", headers={"Authorization": f"Bearer {token()}", "User-Agent": "profile-readme",
                                                                             "Accept": f"application/vnd.github.{'raw' if raw else 'json'}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            text = r.read().decode("utf8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (404, 409):        # missing, or an empty repo
            return None
        raise
    return text if raw else json.loads(text)


# numbers the captions quote, read from the projects' own docs: repo, file, pattern, and what it said when I wrote this
FACTS = {
    "area": ("Geospatial-file-measurement-API", "README.md", r"area error under about ([\d.]+)%", "0.2"),
    "loans": ("Loan-Performance-Intelligence-Engine", "README.md", r"\*\*([\d,]{7,}) loan-months", "8,043,681"),
    "cars": ("gatehouse", "README.md", r"(\d+) simultaneous check-ins produce", "40"),
    "back": ("Raft_Consensus_Algorithm", "docs/BENCHMARKS.md", r"Write unavailability[^|]*\|\s*(\d+) ms", "353"),
    "replies": ("Handoff", "README.md", r"grounded in (\d+) retrieved replies", "4"),
}


def facts():
    out, missed = {}, []

    def one(k):
        repo, path, pattern, _ = FACTS[k]
        return k, re.search(pattern, rest(f"repos/{USER}/{repo}/contents/{path}", raw=True) or "")
    with ThreadPoolExecutor(5) as pool:
        for k, m in pool.map(one, FACTS):
            out[k] = m[1] if m else FACTS[k][3]
            if not m:
                missed.append(k)
    out["loans"] = f"{int(out['loans'].replace(',', '')) / 1e6:.1f}".removesuffix(".0")
    if missed:
        print("Kept the last known number for:", ", ".join(missed))
    return out


MANIFEST = re.compile(r"(^|/)(package\.json|go\.mod|pyproject\.toml|requirements[^/]*\.txt|Cargo\.toml)$")
FILES = {"docker": r"(^|/)Dockerfile", "actions": r"^\.github/workflows/", "helm": r"(^|/)Chart\.yaml$", "sql": r"\.sql$"}


def dependencies(repo):
    """The packages a repo asks for, plus #marks for the kinds of file it has."""
    tree = rest(f"repos/{USER}/{repo}/git/trees/HEAD?recursive=1")
    if not tree:
        return set()
    paths = [t["path"] for t in tree["tree"] if t["type"] == "blob" and "node_modules/" not in t["path"]]
    found = {f"#{k}" for k, rx in FILES.items() if any(re.search(rx, p) for p in paths)}
    for p in [p for p in paths if MANIFEST.search(p)][:12]:
        text = rest(f"repos/{USER}/{repo}/contents/{urllib.request.quote(p)}", raw=True) or ""
        if p.endswith("package.json"):
            try:
                j = json.loads(text)
            except ValueError:
                continue
            found |= {*j.get("dependencies", {}), *j.get("devDependencies", {})}
        else:
            # one package per line or per quoted string, so a word in a comment or a description is not a dependency
            text = re.sub(r"(?m)(^|\s)(#|//).*$", "", text)
            found |= {m.lower() for m in re.findall(r"""(?m)^\s*([A-Za-z][\w.\-/]*)(?=\s*(?:\[|[=<>~!;]|$|\sv\d))""", text)}
            found |= {m.lower() for m in re.findall(r"""["']([A-Za-z][\w.\-]*)(?:\[[^\]]*\])?(?:\s*[=<>~!][^"']*)?["']""", text)}
            found |= {m.lower() for m in re.findall(r"([a-z][\w.\-]*\.[a-z]+/[\w.\-/]+) v\d", text)}
    return found


def usage(repos, prs):
    """[(packages and marks, languages)] for each public repo, then for each project upstream that took or is reviewing my work."""
    with ThreadPoolExecutor(8) as pool:
        deps = list(pool.map(dependencies, [r["name"] for r in repos]))
    out = []
    for r, found in zip(repos, deps):
        size = sum(e["size"] for e in r["languages"]["edges"]) or 1
        out.append((found, {e["node"]["name"] for e in r["languages"]["edges"] if e["size"] / size >= .1}))
    up = {p["repository"]["name"]: p["repository"]["primaryLanguage"] for p in prs if p["state"] != "CLOSED"}
    return out + [(set(), {v["name"]}) for v in up.values() if v]


def github():
    since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY, "variables": {"since": since}}).encode(),
                                 {"Authorization": f"Bearer {token()}", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        raise SystemExit(out["errors"])
    # real projects only: no classroom repos, no domain registrations
    prs = [p for p in out["data"]["search"]["nodes"] if p and p["repository"]["owner"]["login"] not in (USER, "is-a-dev") and p["repository"]["stargazerCount"] >= 20]
    cal = out["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = []
    for w in cal["weeks"]:
        n = [d["contributionCount"] for d in w["contributionDays"]]
        weeks.append((date.fromisoformat(w["contributionDays"][0]["date"]), sum(n), sum(c > 0 for c in n)))
    return out["data"]["user"]["repositories"]["nodes"], prs, (cal["totalContributions"], weeks)


def valid(header):
    """Is this a real block header? Its double SHA-256 has to be under the target it carries."""
    if len(header) != 80:
        return False
    bits = int.from_bytes(header[72:76], "little")
    target = (bits & 0xFFFFFF) << (8 * ((bits >> 24) - 3))
    return int.from_bytes(hashlib.sha256(hashlib.sha256(header).digest()).digest(), "little") <= target


def block():
    """(height, 80 bytes, is it the newest). Falls back to block 840,000 if both explorers are down."""
    for api in ("https://mempool.space/api", "https://blockstream.info/api"):
        try:
            tip = _get(f"{api}/blocks/tip/hash")
            header = bytes.fromhex(_get(f"{api}/block/{tip}/header"))
            height = int(json.loads(_get(f"{api}/block/{tip}"))["height"])
            if valid(header) and hashlib.sha256(hashlib.sha256(header).digest()).digest()[::-1].hex() == tip:
                return height, header, True
        except (OSError, ValueError, KeyError):
            continue
    return 840000, bytes.fromhex((DATA / "block-840000.txt").read_text().strip()), False


def sun(now):
    """Longitude and latitude, in degrees, of the point with the sun straight overhead."""
    d = (now - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 86400
    g = math.radians(357.529 + .98560028 * d)
    q = 280.459 + .98564736 * d
    lam = math.radians(q + 1.915 * math.sin(g) + .02 * math.sin(2 * g))
    e = math.radians(23.439 - .00000036 * d)
    ra = math.degrees(math.atan2(math.cos(e) * math.sin(lam), math.cos(lam)))
    gmst = (18.697374558 + 24.06570982441908 * d) % 24 * 15
    return (ra - gmst + 180) % 360 - 180, math.degrees(math.asin(math.sin(e) * math.sin(lam)))


def altitude(lon, lat, s):
    a, b, h = math.radians(lat), math.radians(s[1]), math.radians(lon - s[0])
    return math.degrees(math.asin(math.sin(a) * math.sin(b) + math.cos(a) * math.cos(b) * math.cos(h)))


def day(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(IST)
