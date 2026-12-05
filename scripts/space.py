#!/usr/bin/env python3
"""
Deep-space profile generator for github.com/ketu98

  assets/space-hero.svg       hero: ringed planet, rocket fly-by, starfield
  assets/space-stats.svg      mission telemetry: stats as orbiting planets + rocket fuel mix (languages)
  assets/space-mission-*.svg  one planet card per project
  assets/space-starmap.svg    last 12 months of contributions as a star map, with a rocket crossing it

Live numbers come from the GitHub GraphQL API (GH_TOKEN).
Without a token, `python scripts/space.py --sample` renders with sample data.
"""
import json, math, os, random, sys, urllib.request
from datetime import datetime, timezone, date, timedelta
from html import escape

USER = os.environ.get("GH_USER", "ketu98")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

SANS = "'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono',Consolas,'DejaVu Sans Mono',monospace"
CYAN, PINK, VIOLET, GOLD = "#7cc4f0", "#ef8f7a", "#a5a1f0", "#f2c46d"  # sky, coral, periwinkle, gold


# ─────────────────────────────── data ────────────────────────────────
def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "space-profile"},
    )
    with urllib.request.urlopen(req, timeout=40) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def fetch(token):
    q = """query($login:String!){ user(login:$login){
      createdAt followers{totalCount}
      contributionsCollection{ contributionYears
        contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount date weekday } } } }
      repositories(ownerAffiliations:OWNER, isFork:false, first:100, privacy:PUBLIC){
        totalCount
        nodes{ stargazerCount primaryLanguage{ name color }
          languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } } } } }"""
    u = gql(q, {"login": USER}, token)["user"]
    commits = 0
    for y in u["contributionsCollection"]["contributionYears"]:
        cq = """query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
          contributionsCollection(from:$from,to:$to){ totalCommitContributions restrictedContributionsCount } } }"""
        cc = gql(cq, {"login": USER, "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"},
                 token)["user"]["contributionsCollection"]
        commits += cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        primary = (repo["primaryLanguage"] or {}).get("name")
        seen = set()
        for e in repo["languages"]["edges"]:
            n = CANON.get(e["node"]["name"], e["node"]["name"])
            if n in MARKUP or n in seen:
                continue
            seen.add(n)
            is_primary = CANON.get(primary, primary) == n
            slot = langs.setdefault(n, [0, LANG_COLORS.get(n, e["node"]["color"] or "#94a3b8"), 0])
            slot[0] += 3 if is_primary else 1   # weight: main language of a repo counts 3x
            slot[2] += 1                        # number of repos using it
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["weekday"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    return {
        "created": u["createdAt"][:10], "followers": u["followers"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "commits": commits, "langs": langs, "weeks": weeks, "year_total": cal["totalContributions"],
    }


def sample():
    rnd = random.Random(98)
    start = date.today() - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)
    weeks, d = [], start
    while d <= date.today():
        wk = []
        for _ in range(7):
            if d > date.today():
                break
            c = rnd.choice([0, 0, 0, 1, 2, 4, 7]) if rnd.random() < .45 else 0
            wk.append((d.isoformat(), (d.weekday() + 1) % 7, c))
            d += timedelta(days=1)
        weeks.append(wk)
    return {"created": "2017-03-01", "followers": 0, "repos": 16, "stars": 0, "commits": 97,
            "langs": {"C#": [16, "#9b6fd6", 6], "Python": [9, "#4f86c6", 4], "JavaScript": [8, "#e6c84f", 5],
                      "TypeScript": [3, "#4a8fd4", 1], "HCL": [2, "#8a6fd1", 1], "Java": [1, "#b07219", 1]},
            "weeks": weeks, "year_total": sum(c for w in weeks for _, _, c in w)}


# Fuel mix counts repositories, not bytes: generated HTML/notebook output would
# otherwise drown out lean C# source. Markup is not counted as code.
PRIMARY_STACK = "C#"
PRIMARY_SHARE = 0.35   # C# always fills 35% of the tank; the other 65% is split by real repo data
MARKUP = {"HTML", "CSS", "SCSS", "Less", "Dockerfile", "Shell", "PowerShell", "Batchfile",
          "Makefile", "Procfile", "Jinja", "Handlebars", "Mustache"}
CANON = {"Jupyter Notebook": "Python"}
LANG_COLORS = {"C#": "#9b6fd6", "Python": "#4f86c6", "JavaScript": "#e6c84f", "TypeScript": "#4a8fd4",
               "HCL": "#8a6fd1", "Bicep": "#5aa9c9"}


# ───────────────────────────── drawing kit ─────────────────────────────
def head(W, H, css=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<style>
  text{{font-family:{SANS};fill:#e5e7eb}}
  .mono{{font-family:{MONO};letter-spacing:.12em}}
  .tw{{animation:tw 3s ease-in-out infinite}} @keyframes tw{{0%,100%{{opacity:1}}50%{{opacity:.15}}}}
  .flame{{transform-box:fill-box;transform-origin:100% 50%;animation:fl .12s ease-in-out infinite alternate}}
  @keyframes fl{{from{{transform:scaleX(.75)}}to{{transform:scaleX(1.15)}}}}
  .flameV{{transform-box:fill-box;transform-origin:50% 0%;animation:flv .12s ease-in-out infinite alternate}}
  @keyframes flv{{from{{transform:scaleY(.75)}}to{{transform:scaleY(1.2)}}}}
  .bob{{animation:bob 4s ease-in-out infinite}} @keyframes bob{{50%{{transform:translateY(-6px)}}}}
  .fade{{opacity:0;animation:fade .9s ease-out forwards}} @keyframes fade{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
  {css}
</style>
<defs>
  <linearGradient id="space" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#060a1a"/><stop offset=".55" stop-color="#0e1536"/><stop offset="1" stop-color="#0a2140"/></linearGradient>
  <radialGradient id="neb1"><stop offset="0" stop-color="#4f46e5" stop-opacity=".32"/><stop offset="1" stop-color="#4f46e5" stop-opacity="0"/></radialGradient>
  <radialGradient id="neb2"><stop offset="0" stop-color="#e07a5f" stop-opacity=".2"/><stop offset="1" stop-color="#e07a5f" stop-opacity="0"/></radialGradient>
  <radialGradient id="neb3"><stop offset="0" stop-color="#0e7490" stop-opacity=".32"/><stop offset="1" stop-color="#0e7490" stop-opacity="0"/></radialGradient>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="bigglow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>
  <linearGradient id="title" x1="0" x2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#fde9bf"/><stop offset="1" stop-color="#f2b766"/></linearGradient>
  <linearGradient id="hull" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#cbd5e1"/><stop offset="1" stop-color="#64748b"/></linearGradient>
  <linearGradient id="hullV" x1="0" x2="1"><stop offset="0" stop-color="#64748b"/><stop offset=".4" stop-color="#ffffff"/><stop offset="1" stop-color="#94a3b8"/></linearGradient>
  <linearGradient id="fire" x1="1" x2="0"><stop offset="0" stop-color="#fff7ae"/><stop offset=".35" stop-color="#fbbf24"/><stop offset=".75" stop-color="#f97316"/><stop offset="1" stop-color="#f43f5e" stop-opacity="0"/></linearGradient>
  <linearGradient id="fireV" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff7ae"/><stop offset=".35" stop-color="#fbbf24"/><stop offset=".75" stop-color="#f97316"/><stop offset="1" stop-color="#f43f5e" stop-opacity="0"/></linearGradient>
  <linearGradient id="trail" x1="0" x2="1"><stop offset="0" stop-color="#7cc4f0" stop-opacity="0"/><stop offset="1" stop-color="#7cc4f0" stop-opacity=".5"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="14" fill="url(#space)"/>
"""


def stars(W, H, n, seed, avoid=None):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.choice([.4, .5, .6, .7, .9, 1.1, 1.4])
        op = rnd.uniform(.4, 1)
        cls = ' class="tw"' if rnd.random() < .35 else ""
        delay = f' style="animation-delay:{rnd.uniform(0, 3):.2f}s;animation-duration:{rnd.uniform(2, 5):.1f}s"' if cls else ""
        col = rnd.choice(["#ffffff", "#ffffff", "#e0ecff", "#ffe8c2", "#cfe6ff"])
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" opacity="{op:.2f}"{cls}{delay}/>')
        if r >= 1.4 and rnd.random() < .5:  # sparkle
            out.append(f'<path d="M{x-4:.1f} {y:.1f}H{x+4:.1f}M{x:.1f} {y-4:.1f}V{y+4:.1f}" stroke="#fff" stroke-width=".5" opacity=".6"{cls}{delay}/>')
    return "\n".join(out)


def nebulae(W, H, spots):
    return "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#{g})"/>' for x, y, rx, ry, g in spots)


def planet(pid, cx, cy, r, light, base, dark, bands=None, ring=None, ring_tilt=-16, atmo=None):
    """sphere with highlight, optional bands, terminator shadow and ring (split back/front)."""
    d = [f"""<defs>
  <radialGradient id="{pid}s" cx=".34" cy=".3" r=".85"><stop offset="0" stop-color="{light}"/><stop offset=".5" stop-color="{base}"/><stop offset="1" stop-color="{dark}"/></radialGradient>
  <radialGradient id="{pid}t" cx=".3" cy=".28" r=".95"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".7"/></radialGradient>
  <clipPath id="{pid}c"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
  <linearGradient id="{pid}r" x1="0" x2="1"><stop offset="0" stop-color="{ring or light}" stop-opacity=".1"/><stop offset=".5" stop-color="{ring or light}" stop-opacity=".9"/><stop offset="1" stop-color="{ring or light}" stop-opacity=".15"/></linearGradient>
</defs>"""]
    rx, ry = r * 1.85, r * .36
    if ring:  # back half of ring
        d.append(f'<g transform="rotate({ring_tilt} {cx} {cy})">'
                 f'<path d="M{cx-rx} {cy} A{rx} {ry} 0 0 1 {cx+rx} {cy}" fill="none" stroke="url(#{pid}r)" stroke-width="{r*.14:.1f}"/>'
                 f'<path d="M{cx-rx*.8} {cy} A{rx*.8} {ry*.8} 0 0 1 {cx+rx*.8} {cy}" fill="none" stroke="url(#{pid}r)" stroke-width="{r*.05:.1f}" opacity=".7"/></g>')
    if atmo:
        d.append(f'<circle cx="{cx}" cy="{cy}" r="{r*1.1:.1f}" fill="{atmo}" opacity=".3" filter="url(#bigglow)"/>')
    d.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{pid}s)"/>')
    if bands:
        d.append(f'<g clip-path="url(#{pid}c)" opacity=".5">')
        for off, h, col in bands:
            d.append(f'<ellipse cx="{cx}" cy="{cy + off*r:.1f}" rx="{r*1.2:.1f}" ry="{h*r:.1f}" fill="{col}"/>')
        d.append("</g>")
    d.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{pid}t)"/>')
    if ring:  # front half
        d.append(f'<g transform="rotate({ring_tilt} {cx} {cy})">'
                 f'<path d="M{cx-rx} {cy} A{rx} {ry} 0 0 0 {cx+rx} {cy}" fill="none" stroke="url(#{pid}r)" stroke-width="{r*.14:.1f}"/>'
                 f'<path d="M{cx-rx*.8} {cy} A{rx*.8} {ry*.8} 0 0 0 {cx+rx*.8} {cy}" fill="none" stroke="url(#{pid}r)" stroke-width="{r*.05:.1f}" opacity=".7"/></g>')
    return "\n".join(d)


def rocket(scale=1.0):
    """rocket pointing to +x, origin at its centre."""
    s = scale
    return f"""<g transform="scale({s})">
  <path class="flame" d="M-34 0 L-62 -7 Q-80 0 -62 7 Z" fill="url(#fire)"/>
  <path class="flame" d="M-34 0 L-50 -3.5 Q-58 0 -50 3.5 Z" fill="#fff7ae" style="animation-duration:.09s"/>
  <path d="M-30 -9 L-40 -20 L-16 -9 Z" fill="#c8554f"/><path d="M-30 9 L-40 20 L-16 9 Z" fill="#b04842"/>
  <path d="M-34 -9 H14 Q34 -9 44 0 Q34 9 14 9 H-34 Z" fill="url(#hull)"/>
  <path d="M22 -7.2 Q38 -6 44 0 Q38 6 22 7.2 Z" fill="#c8554f"/>
  <rect x="-36" y="-7" width="5" height="14" rx="1.5" fill="#475569"/>
  <circle cx="4" cy="0" r="4.6" fill="#334155" stroke="#e2e8f0" stroke-width="1.6"/>
  <circle cx="5.4" cy="-1.4" r="1.4" fill="#cbd5e1"/>
  <path d="M-22 0 H-2" stroke="#c8554f" stroke-width="2"/>
</g>"""


def rocket_up(x, y, w=34, h=120):
    """vertical rocket, nose up, top-left at x,y"""
    cx = x + w / 2
    return f"""<g>
  <path d="M{cx} {y} Q{x+w+2} {y+30} {x+w} {y+46} H{x} Q{x-2} {y+30} {cx} {y} Z" fill="#c8554f"/>
  <rect x="{x}" y="{y+44}" width="{w}" height="{h-44}" fill="url(#hullV)"/>
  <path d="M{x} {y+h-30} L{x-16} {y+h+8} L{x} {y+h} Z" fill="#b04842"/>
  <path d="M{x+w} {y+h-30} L{x+w+16} {y+h+8} L{x+w} {y+h} Z" fill="#9a3d38"/>
  <rect x="{x+6}" y="{y+h}" width="{w-12}" height="7" rx="2" fill="#475569"/>
  <path class="flameV" d="M{x+7} {y+h+7} L{cx} {y+h+52} L{x+w-7} {y+h+7} Z" fill="url(#fireV)"/>
  <path class="flameV" d="M{x+11} {y+h+7} L{cx} {y+h+30} L{x+w-11} {y+h+7} Z" fill="#fff7ae" style="animation-duration:.09s"/>
</g>"""


# ───────────────────────────── HERO ─────────────────────────────
def hero(s):
    W, H = 900, 400
    css = """
  .ringspin{animation:none}
"""
    o = [head(W, H, css)]
    o.append(nebulae(W, H, [(700, 120, 330, 200, "neb1"), (180, 360, 300, 140, "neb2"), (520, 40, 260, 120, "neb3")]))
    o.append(stars(W, H, 170, 11))
    # distant small planet
    o.append(planet("pm", 520, 70, 12, "#d7f0ff", "#4f9cd6", "#0b2540"))
    # main planet
    o.append(planet("pb", 735, 238, 104, "#fff1d0", "#d9a35c", "#3a2312",
                    bands=[(-.45, .07, "#fbe3b4"), (-.18, .05, "#a86a32"), (.12, .09, "#f0c487"), (.46, .06, "#8a5428")],
                    ring="#f8dfae", ring_tilt=-17, atmo="#f2b766"))
    # moon orbit
    o.append('<path id="moonorbit" d="M555 300 A190 60 -17 1 1 915 190 A190 60 -17 1 1 555 300" fill="none"/>')
    o.append('<g><circle r="9" fill="#e2e8f0"/><circle r="9" fill="#0f172a" opacity=".45" transform="translate(3 2)"/>'
             '<animateMotion dur="14s" repeatCount="indefinite"><mpath href="#moonorbit"/></animateMotion></g>')
    # rocket fly-by
    path = "M-80 372 Q380 392 565 255 T1000 -50"
    o.append(f'<path d="{path}" fill="none" stroke="url(#trail)" stroke-width="1.2" stroke-dasharray="2 7" opacity=".7"/>')
    o.append(f'<g>{rocket(.95)}<animateMotion dur="9s" repeatCount="indefinite" rotate="auto" path="{path}" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines=".45 0 .55 1"/></g>')
    # copy
    o.append(f'<text x="52" y="92" class="mono fade" style="font-size:12px;fill:{CYAN}">◉ MISSION CONTROL · BANGALORE, INDIA</text>')
    o.append('<text x="48" y="160" class="fade" style="font-size:64px;font-weight:800;fill:url(#title);letter-spacing:-.01em;animation-delay:.15s">Aniket Ghosh</text>')
    o.append('<text x="52" y="200" class="fade" style="font-size:22px;font-weight:600;animation-delay:.3s">Senior Backend Engineer</text>')
    o.append(f'<text x="52" y="228" class="fade" style="font-size:15px;fill:#9ccdf2;animation-delay:.45s">.NET · Azure · Distributed Systems · Infra as Code</text>')
    o.append(f'<text x="52" y="262" class="fade" style="font-size:14px;fill:#cbd5e1;font-style:italic;animation-delay:.6s">“I build backends that never fall out of orbit.”</text>')
    # pills
    def pill(x, y, w, txt, dot):
        return (f'<g class="fade" style="animation-delay:.8s"><rect x="{x}" y="{y}" width="{w}" height="28" rx="14" fill="#ffffff" fill-opacity=".07" stroke="#ffffff" stroke-opacity=".2"/>'
                f'<circle cx="{x+16}" cy="{y+14}" r="4.5" fill="{dot}"><animate attributeName="opacity" values="1;.3;1" dur="1.8s" repeatCount="indefinite"/></circle>'
                f'<text x="{x+28}" y="{y+18.5}" style="font-size:12.5px;font-weight:600">{txt}</text></g>')
    o.append(pill(52, 288, 186, "Open to remote roles", "#5fd39a"))
    o.append(pill(248, 288, 226, "@ Bosch Global Software Tech", CYAN))
    o.append("</svg>")
    return "\n".join(o)


# ───────────────────────────── STATS ─────────────────────────────
def stats_sheet(s):
    W, H = 900, 420
    o = [head(W, H)]
    o.append(nebulae(W, H, [(260, 210, 280, 190, "neb1"), (700, 300, 240, 160, "neb3"), (820, 60, 160, 100, "neb2")]))
    o.append(stars(W, H, 120, 23))
    o.append(f'<text x="36" y="44" class="mono" style="font-size:11px;fill:{CYAN}">◉ MISSION TELEMETRY</text>')
    o.append('<text x="36" y="70" style="font-size:22px;font-weight:700">The ketu98 system</text>')

    cx, cy = 270, 250
    years = datetime.now(timezone.utc).year - int(s["created"][:4])
    items = [("REPOS", s["repos"], "#7cc4f0", 7), ("COMMITS", s["commits"], "#ef8f7a", 9),
             ("CONTRIB · 12 MO", s["year_total"], "#f2c46d", 8), ("LANGUAGES", len(s["langs"]), "#a5a1f0", 10),
             ("YEARS IN ORBIT", years, "#6fd3a6", 8)]
    if s["stars"]:
        items.insert(2, ("STARS", s["stars"], "#e7d8bb", 7))
    n = len(items)
    radii = [(78 + i * 40, (78 + i * 40) * .4) for i in range(n)]
    # sun
    o.append(f'<circle cx="{cx}" cy="{cy}" r="46" fill="#f2b766" opacity=".45" filter="url(#bigglow)"/>')
    o.append(planet("sun", cx, cy, 30, "#fff6dc", "#f2b766", "#a3561c"))
    o.append(f'<text x="{cx}" y="{cy+4}" text-anchor="middle" class="mono" style="font-size:9.5px;font-weight:700;fill:#2b1d0c;letter-spacing:.06em">ketu98</text>')
    rnd = random.Random(5)
    for i, ((rx, ry), (label, val, col, pr)) in enumerate(zip(radii, items)):
        o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry:.1f}" fill="none" stroke="#ffffff" stroke-opacity=".13" stroke-dasharray="{"3 5" if i % 2 else "0"}"/>')
        start = (i * .29 + .1) % 1
        dur = 40 + i * 18
        p = f"M{cx+rx} {cy} A{rx} {ry:.1f} 0 1 1 {cx-rx} {cy} A{rx} {ry:.1f} 0 1 1 {cx+rx} {cy}"
        o.append(f'<g><circle r="{pr+6}" fill="{col}" opacity=".25" filter="url(#bigglow)"/><circle r="{pr}" fill="{col}"/>'
                 f'<circle r="{pr}" fill="#000" opacity=".35" transform="translate({pr*.35:.1f} {pr*.3:.1f}) scale(.85)"/>'
                 f'<text y="{-pr-16}" text-anchor="middle" style="font-size:19px;font-weight:800;fill:{col};paint-order:stroke;stroke:#0b0820;stroke-width:4px">{val:,}</text>'
                 f'<text y="{-pr-5}" text-anchor="middle" class="mono" style="font-size:8px;fill:#cbd5e1;paint-order:stroke;stroke:#0b0820;stroke-width:3px">{label}</text>'
                 f'<animateMotion dur="{dur}s" begin="-{start*dur:.1f}s" repeatCount="indefinite" path="{p}"/></g>')

    # fuel mix rocket
    prim = s["langs"].get(PRIMARY_STACK, [0, LANG_COLORS.get(PRIMARY_STACK, "#9b6fd6"), 0])
    rest = sorted(((n, v) for n, v in s["langs"].items() if n != PRIMARY_STACK), key=lambda kv: -kv[1][0])
    rest_total = sum(v[0] for _, v in rest) or 1
    rows = [(PRIMARY_STACK, PRIMARY_SHARE, prim[1], prim[2])]
    for n, v in rest[:4]:
        rows.append((n, (1 - PRIMARY_SHARE) * v[0] / rest_total, v[1], v[2]))
    if rest[4:]:
        rows.append(("Other", (1 - PRIMARY_SHARE) * sum(v[0] for _, v in rest[4:]) / rest_total, "#64748b",
                     sum(v[2] for _, v in rest[4:])))
    total = 1.0
    rx0, ry0, rw, rh = 640, 138, 44, 205
    o.append(f'<text x="560" y="44" class="mono" style="font-size:11px;fill:{PINK}">◉ FUEL MIX</text>')
    o.append('<text x="560" y="70" style="font-size:22px;font-weight:700">What I code in</text>')
    o.append(f'<g class="bob">{rocket_up(rx0, ry0 - 40, rw, rh + 40)}')
    # fuel segments in the body
    seg_top, seg_h = ry0 + 10, rh - 18
    yy = seg_top
    o.append(f'<clipPath id="tank"><rect x="{rx0+7}" y="{seg_top}" width="{rw-14}" height="{seg_h}" rx="6"/></clipPath>')
    o.append(f'<rect x="{rx0+5}" y="{seg_top-2}" width="{rw-10}" height="{seg_h+4}" rx="7" fill="#0f172a"/>')
    o.append('<g clip-path="url(#tank)">')
    mids = []
    for name, size, col, nrepos in rows:
        h = seg_h * size / total
        col = mute(col)
        o.append(f'<rect x="{rx0+7}" y="{yy:.1f}" width="{rw-14}" height="{h:.1f}" fill="{col}"/>'
                 f'<rect x="{rx0+7}" y="{yy:.1f}" width="{(rw-14)*.35:.1f}" height="{h:.1f}" fill="#fff" opacity=".18"/>')
        mids.append((yy + h / 2, name, (nrepos, 100 * size), col))
        yy += h
    o.append('</g></g>')
    # labels, spread so they never collide
    ly = [m[0] for m in mids]
    for i in range(1, len(ly)):
        ly[i] = max(ly[i], ly[i - 1] + 34)
    shift = max(0, ly[-1] - (ry0 + rh + 10)) if ly else 0
    ly = [y - shift for y in ly]
    for (my, name, (nrepos, pct), col), lyy in zip(mids, ly):
        sub = f"{pct:.0f}% · " + ("primary stack" if name == PRIMARY_STACK else f"{nrepos} repo{'s' if nrepos != 1 else ''}")
        o.append(f'<path d="M{rx0+rw+4} {my:.1f} C{rx0+rw+30} {my:.1f} {rx0+rw+30} {lyy:.1f} {rx0+rw+50} {lyy:.1f}" fill="none" stroke="{col}" stroke-opacity=".7"/>'
                 f'<circle cx="{rx0+rw+52}" cy="{lyy:.1f}" r="3" fill="{col}"/>'
                 f'<text x="{rx0+rw+62}" y="{lyy+1:.1f}" style="font-size:14px;font-weight:700">{escape(name)}</text>'
                 f'<text x="{rx0+rw+62}" y="{lyy+15:.1f}" class="mono" style="font-size:10px;fill:{GOLD if name == PRIMARY_STACK else "#94a3b8"}">{sub}</text>')
    o.append("</svg>")
    return "\n".join(o)


# ───────────────────────────── MISSIONS ─────────────────────────────
MISSIONS = [
    ("1", "WORKFLOW ENGINE", "Multi-level approval routing, parallel or sequential, behind versioned REST APIs.",
     [".NET 9", "ASP.NET Core", "MediatR"],
     dict(light="#e6f6ff", base="#5aa9c9", dark="#0b2a3a", bands=[(-.35, .06, "#bfe6f5"), (.2, .08, "#2f7695")],
          ring="#cfeaf7", atmo="#5aa9c9"), 0),
    ("2", "RESEARCH-ENGINE", "Topic in, journal-style paper out. It pulls the data, reads the papers and runs the stats.",
     ["Python", "OpenAlex", "Econometrics"],
     dict(light="#fff0cf", base="#d4a050", dark="#3a2410", bands=[(-.5, .07, "#e3cfa8"), (-.2, .06, "#7a5a36"), (.1, .09, "#cfb085"), (.45, .07, "#5c4329")]), 0),
    ("3", "INDIA IN NUMBERS", "India explained in sourced numbers: daily facts, tech deep-dives and free exam prep.",
     ["Data stories", "Daily", "Exam prep"],
     dict(light="#ffd2ac", base="#d0703f", dark="#3a150a", bands=[(-.3, .08, "#d99a72"), (.15, .06, "#7a3b22"), (.42, .05, "#e5b48e")], atmo="#b4673f"), 0),
    ("4", "SOHOGI SPACE", "A space-learning platform: live 3D solar system, tonight's sky and real-time satellite tracking.",
     ["FastAPI", "Three.js", "D3"],
     dict(light="#d9d6ff", base="#6b63d9", dark="#141038", bands=[(-.4, .06, "#bcb8ff"), (.3, .08, "#3f379e")], atmo="#7b73f0"), 2),
]


def mute(hexcol, k=.22, toward=(100, 110, 125)):
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(int(c + (t - c) * k) for c, t in zip((r, g, b), toward))


def wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur]


def mission_card(num, name, desc, chips, p, moons=0):
    W, H = 440, 220
    o = [head(W, H)]
    o.append(nebulae(W, H, [(90, 110, 160, 130, "neb1"), (380, 200, 160, 90, "neb3")]))
    o.append(stars(W, H, 55, int(num) * 7))
    o.append(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="#ffffff" stroke-opacity=".14"/>')
    o.append(f'<g class="bob" style="animation-duration:{4+int(num)*.6:.1f}s">{planet(f"m{num}", 92, 112, 50, **p)}</g>')
    if moons:
        for r, dur in [(72, 7), (88, 11)][:moons]:
            o.append(f'<g><circle r="3.5" fill="#cbd5e1"/><animateMotion dur="{dur}s" repeatCount="indefinite" path="M{92+r} 112 A{r} {r*.35:.1f} -15 1 1 {92-r} 112 A{r} {r*.35:.1f} -15 1 1 {92+r} 112"/></g>')
    x = 186
    o.append(f'<text x="{x}" y="46" class="mono" style="font-size:10px;fill:{CYAN}">MISSION 0{num}</text>')
    o.append(f'<text x="{x}" y="74" style="font-size:22px;font-weight:800;fill:url(#title)">{escape(name)}</text>')
    for i, ln in enumerate(wrap(desc, 33)):
        o.append(f'<text x="{x}" y="{100+i*18}" style="font-size:13px;fill:#cbd5e1">{escape(ln)}</text>')
    cxp = x
    for c in chips:
        w = len(c) * 6.3 + 18
        if cxp + w > W - 14:
            break
        o.append(f'<rect x="{cxp}" y="168" width="{w:.0f}" height="22" rx="11" fill="#ffffff" fill-opacity=".08" stroke="#ffffff" stroke-opacity=".2"/>'
                 f'<text x="{cxp + w/2:.1f}" y="183" text-anchor="middle" style="font-size:11px;font-weight:600;fill:#e2e8f0">{escape(c)}</text>')
        cxp += w + 6
    o.append(f'<text x="{W-18}" y="{H-12}" text-anchor="end" class="mono" style="font-size:8.5px;fill:#64748b">LAUNCH ↗</text>')
    o.append("</svg>")
    return "\n".join(o)


# ───────────────────────────── STAR MAP ─────────────────────────────
def starmap(s):
    W, H = 900, 270
    o = [head(W, H)]
    o.append(nebulae(W, H, [(300, 150, 320, 120, "neb1"), (700, 120, 280, 110, "neb2"), (120, 60, 200, 90, "neb3")]))
    o.append(stars(W, H, 70, 41))
    o.append(f'<text x="36" y="40" class="mono" style="font-size:11px;fill:{CYAN}">◉ STAR MAP · LAST 12 MONTHS</text>')
    o.append(f'<text x="{W-36}" y="40" text-anchor="end" style="font-size:14px;font-weight:700">'
             f'<tspan style="fill:{GOLD}">{s["year_total"]:,}</tspan> contributions · every star is a day</text>')
    weeks = s["weeks"]
    cell = 14.6
    x0 = (W - len(weeks) * cell) / 2 + cell / 2
    y0 = 82
    mx = max([c for w in weeks for _, _, c in w] + [1])
    rnd = random.Random(3)
    seen = set()
    for wi, wk in enumerate(weeks):
        for d, wd, c in wk:
            x, y = x0 + wi * cell, y0 + wd * cell
            if c == 0:
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.1" fill="#94a3b8" opacity=".28"/>')
            else:
                t = math.sqrt(c / mx)
                r = 2 + 3.6 * t
                col = CYAN if t < .35 else ("#ffffff" if t < .7 else GOLD)
                tw = f' class="tw" style="animation-delay:{rnd.uniform(0,3):.2f}s"' if rnd.random() < .5 else ""
                o.append(f'<g{tw}><circle cx="{x:.1f}" cy="{y:.1f}" r="{r*2.1:.1f}" fill="{col}" opacity=".16"/>'
                         f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" filter="url(#glow)"/>'
                         f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*.4:.1f}" fill="#fff"/></g>')
        dd = date.fromisoformat(wk[0][0])
        if dd.day <= 7 and (dd.year, dd.month) not in seen:
            seen.add((dd.year, dd.month))
            o.append(f'<text x="{x0 + wi*cell - 4:.1f}" y="{y0-16}" class="mono" style="font-size:9px;fill:#94a3b8">{dd.strftime("%b").upper()}</text>')
    # rocket crossing the map
    ymid = y0 + 3 * cell
    path = f"M{x0-80:.0f} {ymid+60:.0f} C{W*.3:.0f} {ymid-70:.0f} {W*.6:.0f} {ymid+80:.0f} {W+80} {ymid-40:.0f}"
    o.append(f'<path d="{path}" fill="none" stroke="url(#trail)" stroke-width="1" stroke-dasharray="2 8" opacity=".6"/>')
    o.append(f'<g>{rocket(.6)}<animateMotion dur="12s" repeatCount="indefinite" rotate="auto" path="{path}"/></g>')
    # legend
    ly = H - 30
    o.append(f'<text x="36" y="{ly+4}" class="mono" style="font-size:9px;fill:#94a3b8">LESS</text>')
    for i, (r, col) in enumerate([(1.1, "#94a3b8"), (2.6, CYAN), (3.8, "#ffffff"), (5, GOLD)]):
        o.append(f'<circle cx="{80 + i*20}" cy="{ly}" r="{r}" fill="{col}" opacity="{.35 if i == 0 else 1}" filter="url(#glow)"/>')
    o.append(f'<text x="{80+4*20}" y="{ly+4}" class="mono" style="font-size:9px;fill:#94a3b8">MORE</text>')
    o.append(f'<text x="{W-36}" y="{ly+4}" text-anchor="end" class="mono" style="font-size:9px;fill:#64748b">REDRAWN DAILY BY GITHUB ACTIONS</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    token = os.environ.get("GH_TOKEN")
    s = sample() if ("--sample" in sys.argv or not token) else fetch(token)
    os.makedirs(ASSETS, exist_ok=True)
    out = {"space-hero.svg": hero(s), "space-stats.svg": stats_sheet(s), "space-starmap.svg": starmap(s)}
    for num, name, desc, chips, p, moons in MISSIONS:
        out[f"space-mission-{num}.svg"] = mission_card(num, name, desc, chips, p, moons)
    for fn, svg in out.items():
        with open(os.path.join(ASSETS, fn), "w", encoding="utf-8") as f:
            f.write(svg)
        print("wrote", fn)


if __name__ == "__main__":
    main()
