#!/usr/bin/env python3
"""
Blueprint profile generator for github.com/ketu98

Draws the profile as a set of engineering drawing sheets (SVG):
  assets/bp-title.svg      SHEET 01  title sheet + exploded view of the stack
  assets/bp-spec.svg       SHEET 02  system schematic + live performance data
  assets/bp-skyline.svg    SHEET 03  "city of commits": 52 weeks of contributions as an elevation drawing
  assets/bp-card-*.svg     DETAIL A-D project detail drawings

Live numbers come from the GitHub GraphQL API (GH_TOKEN). Without a token,
`python scripts/blueprint.py --sample` renders with sample data.
"""
import json, math, os, random, sys, urllib.request
from datetime import datetime, timezone, date
from html import escape

USER = os.environ.get("GH_USER", "ketu98")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

BG = "#0b3270"
INK = "#e8f1ff"
FAINT = "#9fb8e0"
AMBER = "#ffd166"
PENCIL = "#ff8a80"
FONT = "'JetBrains Mono','SFMono-Regular',Consolas,'DejaVu Sans Mono',monospace"


# ─────────────────────────────── data ────────────────────────────────
def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "blueprint-profile"},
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
        contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount date } } } }
      repositories(ownerAffiliations:OWNER, isFork:false, first:100, privacy:PUBLIC){
        totalCount
        nodes{ stargazerCount
          languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name } } } } } } }"""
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
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [(w["contributionDays"][0]["date"], sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]]
    return {
        "created": u["createdAt"][:10], "followers": u["followers"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "commits": commits, "langs": langs, "weeks": weeks[-53:],
        "year_total": cal["totalContributions"],
    }


def sample():
    rnd = random.Random(98)
    today = date.today().toordinal()
    weeks = []
    for i in range(53):
        d = date.fromordinal(today - (52 - i) * 7)
        base = 6 + 10 * math.sin(i / 6) ** 2 + (25 if 40 < i < 50 else 0)
        weeks.append((d.isoformat(), max(0, int(base + rnd.gauss(0, 5)) if rnd.random() > .12 else 0)))
    return {"created": "2019-06-14", "followers": 12, "repos": 19, "stars": 27, "commits": 842,
            "langs": {"C#": 620, "Python": 260, "JavaScript": 180, "HTML": 90, "HCL": 40, "CSS": 30},
            "weeks": weeks, "year_total": sum(c for _, c in weeks)}


# ───────────────────────────── drawing kit ─────────────────────────────
def style(extra=""):
    return f"""<style>
  text{{font-family:{FONT};fill:{INK};letter-spacing:.06em}}
  .t7{{font-size:7.5px;fill:{FAINT};letter-spacing:.14em}}
  .t9{{font-size:9px}} .t10{{font-size:10px}} .t11{{font-size:11px}} .t12{{font-size:12px}}
  .t13{{font-size:13px}} .t16{{font-size:16px;font-weight:700}} .t20{{font-size:20px;font-weight:700}}
  .f{{fill:{FAINT}}} .a{{fill:{AMBER}}} .r{{fill:{PENCIL}}} .b{{font-weight:700}}
  .ln{{fill:none;stroke:{INK};stroke-width:1.2}} .lf{{fill:none;stroke:{FAINT};stroke-width:.8}}
  .dash{{stroke-dasharray:4 3}}
  {extra}
</style>"""


def defs():
    return f"""<defs>
  <pattern id="g1" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="#ffffff" stroke-opacity=".06" stroke-width=".6"/></pattern>
  <pattern id="g5" width="50" height="50" patternUnits="userSpaceOnUse"><path d="M50 0H0V50" fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width=".8"/></pattern>
  <pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="{INK}" stroke-width="1.4" stroke-opacity=".85"/></pattern>
  <pattern id="hatchA" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="{AMBER}" stroke-width="1.6"/></pattern>
  <marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 1L10 5L0 9z" fill="{INK}"/></marker>
  <marker id="arP" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 1L10 5L0 9z" fill="{PENCIL}"/></marker>
  <radialGradient id="vig" cx=".5" cy=".45" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
</defs>"""


def sheet(W, H, sheet_no, title, extra_css=""):
    """background, grid, double border, corner sheet tag"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
{style(extra_css)}{defs()}
<rect width="{W}" height="{H}" rx="6" fill="{BG}"/>
<rect width="{W}" height="{H}" fill="url(#g1)"/><rect width="{W}" height="{H}" fill="url(#g5)"/>
<rect width="{W}" height="{H}" rx="6" fill="url(#vig)"/>
<rect x="8" y="8" width="{W-16}" height="{H-16}" class="ln"/>
<rect x="12" y="12" width="{W-24}" height="{H-24}" class="lf"/>
<text x="24" y="31" class="t7">{escape(sheet_no)}</text>
<text x="24" y="47" class="t13 b">{escape(title)}</text>
<line x1="20" y1="56" x2="{W-20}" y2="56" class="lf"/>
"""


def dim_h(x1, x2, y, label, cls="t9"):
    mid = (x1 + x2) / 2
    return (f'<line x1="{x1}" y1="{y-6}" x2="{x1}" y2="{y+6}" class="lf"/><line x1="{x2}" y1="{y-6}" x2="{x2}" y2="{y+6}" class="lf"/>'
            f'<line x1="{x1+1}" y1="{y}" x2="{x2-1}" y2="{y}" stroke="{INK}" stroke-width=".8" marker-start="url(#ar)" marker-end="url(#ar)"/>'
            f'<rect x="{mid-len(label)*3.4-6}" y="{y-7}" width="{len(label)*6.8+12}" height="14" fill="{BG}"/>'
            f'<text x="{mid}" y="{y+3.5}" text-anchor="middle" class="{cls}">{escape(label)}</text>')


def iso_slab(cx, cy, a, b, t, label, idx):
    top = f"{cx},{cy-b} {cx+a},{cy} {cx},{cy+b} {cx-a},{cy}"
    left = f"{cx-a},{cy} {cx},{cy+b} {cx},{cy+b+t} {cx-a},{cy+t}"
    right = f"{cx+a},{cy} {cx},{cy+b} {cx},{cy+b+t} {cx+a},{cy+t}"
    return (f'<g class="slab s{idx}">'
            f'<polygon points="{left}" fill="url(#hatch)" stroke="{INK}" stroke-width="1"/>'
            f'<polygon points="{right}" fill="{BG}" stroke="{INK}" stroke-width="1"/>'
            f'<polygon points="{top}" fill="{BG}" stroke="{INK}" stroke-width="1.3"/>'
            f'<polygon points="{top}" fill="url(#g1)"/>'
            f'<text x="{cx}" y="{cy+b*.62:.1f}" text-anchor="middle" class="t10 b">{label}</text>'
            f'</g>')


# ───────────────────────────── SHEET 01 ─────────────────────────────
def title_sheet(s):
    W, H = 900, 420
    css = """
  .name{fill:transparent;stroke:#e8f1ff;stroke-width:1.1;stroke-dasharray:260;stroke-dashoffset:260;
        animation:draw 2.6s .2s ease-out forwards, fillin 1s 2.6s forwards}
  @keyframes draw{to{stroke-dashoffset:0}} @keyframes fillin{to{fill:#e8f1ff}}
  .slab{animation:float 5s ease-in-out infinite}
  .s1{animation-delay:-.6s}.s2{animation-delay:-1.2s}.s3{animation-delay:-1.8s}
  @keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
  .fade{opacity:0;animation:fo .6s forwards} @keyframes fo{to{opacity:1}}
  .stamp{transform-origin:770px 120px;transform:rotate(-8deg)}
"""
    o = [sheet(W, H, "SHEET 01 / 03  ·  DWG NO. AG-98-001", "GENERAL ARRANGEMENT: ANIKET GHOSH", css)]
    # name + dimensions
    o.append(dim_h(40, 452, 86, "1 : 1  ·  HUMAN SCALE"))
    o.append(f'<text x="40" y="150" class="name" style="font-size:58px;font-weight:800;letter-spacing:.04em">ANIKET</text>')
    o.append(f'<text x="40" y="214" class="name" style="font-size:58px;font-weight:800;letter-spacing:.04em;animation-delay:.6s,3s">GHOSH</text>')
    o.append(f'<line x1="470" y1="100" x2="470" y2="222" class="lf dash"/>')
    o.append(f'<text x="40" y="246" class="t13 a b fade" style="animation-delay:2.8s">SENIOR BACKEND ENGINEER</text>')
    o.append(f'<text x="40" y="264" class="t11 f fade" style="animation-delay:3s">.NET 9 · AZURE · DISTRIBUTED SYSTEMS · INFRA AS CODE</text>')
    notes = ["NOTES:",
             "1. BUILDS SCALABLE BACKENDS, WORKFLOW ENGINES, SERVERLESS APIS.",
             "2. PROVISIONS AZURE WITH TERRAFORM + AZURE DEVOPS PIPELINES.",
             "3. AFTER HOURS: 3D WEB, DATA RESEARCH TOOLS, HAZARD MODELS.",
             "4. OPEN TO 100% REMOTE BACKEND / CLOUD ROLES."]
    for i, n in enumerate(notes):
        o.append(f'<text x="40" y="{292 + i*13}" class="t9 {"b" if i==0 else "f"} fade" style="animation-delay:{3.2+i*.15:.2f}s">{escape(n)}</text>')

    # exploded isometric stack
    cx, a, b, t = 585, 80, 35, 12
    layers = [("L4", "DELIVERY", "TERRAFORM · AZ DEVOPS"),
              ("L3", "CLOUD RUNTIME", "FUNCTIONS · LOGIC APPS"),
              ("L2", "APPLICATION", "ASP.NET CORE · CQRS"),
              ("L1", "PERSISTENCE", "SQL SERVER · QUEUES")]
    ys = [92, 147, 202, 257]
    for i in reversed(range(4)):
        o.append(iso_slab(cx, ys[i], a, b, t, layers[i][0], i))
    for i, (tag, name, detail) in enumerate(layers):
        y = ys[i]
        o.append(f'<g class="slab s{i}"><circle cx="{cx+a}" cy="{y}" r="2.2" fill="{INK}"/>'
                 f'<polyline points="{cx+a},{y} {cx+a+22},{y-14} {cx+a+34},{y-14}" class="lf"/>'
                 f'<text x="{cx+a+38}" y="{y-16}" class="t10 b"><tspan class="a">{tag}</tspan> {name}</text>'
                 f'<text x="{cx+a+38}" y="{y-4}" class="t9 f">{detail}</text></g>')
    o.append(f'<text x="{cx}" y="{ys[-1]+b+t+22}" text-anchor="middle" class="t7">EXPLODED VIEW · BACKEND STACK · N.T.S.</text>')

    # title block
    rev = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cells = [("DRAWN BY", "ANIKET GHOSH", 130), ("LOCATION", "BANGALORE, IN", 125),
             ("CURRENT POST", "SR. ASSOCIATE · BOSCH GLOBAL SOFTWARE TECH.", 312),
             ("STATUS", "OPEN TO REMOTE", 120), ("REV", rev, 98), ("SHEET", "01 / 03", 75)]
    x, y0 = 20, H - 62
    o.append(f'<rect x="20" y="{y0}" width="{W-40}" height="42" fill="{BG}" class="ln"/>')
    for i, (k, v, w) in enumerate(cells):
        if i:
            o.append(f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y0+42}" class="lf"/>')
        o.append(f'<text x="{x+8}" y="{y0+14}" class="t7">{k}</text>')
        o.append(f'<text x="{x+8}" y="{y0+31}" class="t10 b {"a" if k=="STATUS" else ""}">{escape(v)}</text>')
        x += w
    o.append("</svg>")
    return "\n".join(o)


# ───────────────────────────── SHEET 02 ─────────────────────────────
def box(x, y, w, h, title, sub, accent=False):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{BG}" stroke="{AMBER if accent else INK}" stroke-width="1.3"/>'
            f'<rect x="{x+3}" y="{y+3}" width="{w-6}" height="{h-6}" class="lf"/>'
            f'<text x="{x+w/2}" y="{y+h/2-1}" text-anchor="middle" class="t10 b">{title}</text>'
            f'<text x="{x+w/2}" y="{y+h/2+11}" text-anchor="middle" class="t7">{sub}</text>')


def spec_sheet(s):
    W, H = 900, 430
    o = [sheet(W, H, "SHEET 02 / 03  ·  DWG NO. AG-98-002", "SYSTEM SPECIFICATION: HOW I BUILD")]
    # schematic
    wires = {
        "w1": "M130 115 H180", "w2": "M290 115 H340", "w3": "M395 135 V185",
        "w4": "M395 225 V275", "w5": "M340 205 H290", "w6": "M235 225 V295 H340",
        "w7": "M85 275 V135",
    }
    for k, d in wires.items():
        o.append(f'<path id="{k}" d="{d}" fill="none" stroke="{INK}" stroke-width="1.2" marker-end="url(#ar)"/>')
    o.append(box(40, 95, 90, 40, "CLIENT", "WEB · MOBILE"))
    o.append(box(180, 95, 110, 40, "APIM", "GATEWAY · POLICY"))
    o.append(box(340, 95, 110, 40, "FUNCTIONS", "SERVERLESS API", True))
    o.append(box(340, 185, 110, 40, "MEDIATR", "CQRS · HANDLERS"))
    o.append(box(180, 185, 110, 40, "LOGIC APPS", "WORKFLOWS"))
    # sql cylinder
    o.append(f'<path d="M340 285 v28 a55 9 0 0 0 110 0 v-28" fill="{BG}" stroke="{INK}" stroke-width="1.3"/>'
             f'<ellipse cx="395" cy="285" rx="55" ry="9" fill="{BG}" stroke="{INK}" stroke-width="1.3"/>'
             f'<text x="395" y="309" text-anchor="middle" class="t10 b">SQL SERVER</text>')
    o.append(f'<rect x="40" y="275" width="90" height="56" fill="url(#hatch)" stroke="{INK}" stroke-width="1.3"/>'
             f'<rect x="43" y="286" width="84" height="34" fill="{BG}"/>'
             f'<text x="85" y="301" text-anchor="middle" class="t9 b">TERRAFORM</text>'
             f'<text x="85" y="313" text-anchor="middle" class="t7" style="letter-spacing:.04em">AZ DEVOPS CI/CD</text>')
    o.append(f'<text x="98" y="210" class="t7" transform="rotate(-90 92 210)">PROVISIONS</text>')
    # packets
    for k, dur in [("w1", 2.2), ("w2", 2.2), ("w3", 1.8), ("w4", 1.8), ("w5", 2.4), ("w6", 3), ("w7", 3.2)]:
        o.append(f'<circle r="3" fill="{AMBER}"><animateMotion dur="{dur}s" repeatCount="indefinite"><mpath href="#{k}"/></animateMotion></circle>')
    # reference note
    o.append(f'<rect x="40" y="352" width="410" height="48" class="lf dash"/>')
    o.append(f'<text x="50" y="368" class="t7">REF. BUILD</text>')
    o.append(f'<text x="50" y="383" class="t10 b">ADR WORKFLOW ENGINE</text>')
    o.append(f'<text x="50" y="395" class="t9 f">PARALLEL + SEQUENTIAL MULTI-LEVEL APPROVALS · VERSIONED APIS</text>')

    # performance data table
    x0, y0 = 490, 78
    o.append(f'<line x1="470" y1="70" x2="470" y2="{H-24}" class="lf dash"/>')
    o.append(f'<text x="{x0}" y="{y0}" class="t11 b">TABLE 1 · PERFORMANCE DATA</text>')
    since = s["created"][:4]
    rows = [("PUBLIC REPOSITORIES", s["repos"], "EA"),
            ("COMMITS, ALL TIME", s["commits"], "EA"),
            ("CONTRIBUTIONS, 12 MO", s["year_total"], "EA"),
            ("LANGUAGES IN USE", len(s["langs"]), "EA"),
            ("STARS EARNED", s["stars"], "EA"),
            ("FOLLOWERS", s["followers"], "EA")]
    rows = [(k, f"{v:,}", u) for k, v, u in rows if v] + [("ON GITHUB SINCE", since, "YR")]
    ty = y0 + 10
    o.append(f'<rect x="{x0}" y="{ty}" width="390" height="{18 + 20*len(rows)}" class="ln"/>')
    o.append(f'<rect x="{x0}" y="{ty}" width="390" height="18" fill="#ffffff" fill-opacity=".06"/>')
    for txt, xx, anc in [("PARAMETER", x0+8, "start"), ("VALUE", x0+330, "end"), ("UNIT", x0+380, "end")]:
        o.append(f'<text x="{xx}" y="{ty+12}" text-anchor="{anc}" class="t7">{txt}</text>')
    for i, (k, v, u) in enumerate(rows):
        yy = ty + 18 + 20 * i
        o.append(f'<line x1="{x0}" y1="{yy}" x2="{x0+390}" y2="{yy}" class="lf"/>')
        o.append(f'<text x="{x0+8}" y="{yy+14}" class="t10">{k}</text>')
        o.append(f'<text x="{x0+330}" y="{yy+14}" text-anchor="end" class="t12 b a">{v}</text>')
        o.append(f'<text x="{x0+380}" y="{yy+14}" text-anchor="end" class="t9 f">{u}</text>')
    o.append(f'<line x1="{x0+290}" y1="{ty}" x2="{x0+290}" y2="{ty+18+20*len(rows)}" class="lf"/>'
             f'<line x1="{x0+340}" y1="{ty}" x2="{x0+340}" y2="{ty+18+20*len(rows)}" class="lf"/>')

    # material composition gauges
    gy = ty + 18 + 20 * len(rows) + 30
    o.append(f'<text x="{x0}" y="{gy}" class="t11 b">TABLE 2 · MATERIAL COMPOSITION (BY CODE SIZE)</text>')
    total = sum(s["langs"].values()) or 1
    top = sorted(s["langs"].items(), key=lambda kv: -kv[1])[:5]
    for i, (name, size) in enumerate(top):
        yy = gy + 18 + i * 21
        pct = 100 * size / total
        bw = 230
        short = {"Jupyter Notebook": "JUPYTER", "JavaScript": "JAVASCRIPT", "TypeScript": "TYPESCRIPT"}.get(name, name.upper())[:12]
        o.append(f'<text x="{x0}" y="{yy+8}" class="t10">{escape(short)}</text>')
        o.append(f'<rect x="{x0+100}" y="{yy}" width="{bw}" height="10" class="lf"/>')
        o.append(f'<rect x="{x0+100}" y="{yy}" width="{bw*pct/100:.1f}" height="10" fill="url(#{"hatchA" if i == 0 else "hatch"})">'
                 f'<animate attributeName="width" from="0" to="{bw*pct/100:.1f}" dur="1.4s" begin="{.2+i*.15:.2f}s" fill="freeze"/></rect>')
        for tck in range(0, 101, 10):
            tx = x0 + 100 + bw * tck / 100
            o.append(f'<line x1="{tx:.1f}" y1="{yy+10}" x2="{tx:.1f}" y2="{yy+(14 if tck % 50 == 0 else 12)}" stroke="{FAINT}" stroke-width=".7"/>')
        o.append(f'<text x="{x0+390}" y="{yy+9}" text-anchor="end" class="t10 b {"a" if i == 0 else ""}">{pct:4.1f}%</text>')
    o.append("</svg>")
    return "\n".join(o)


# ───────────────────────────── SHEET 03 ─────────────────────────────
def skyline_sheet(s):
    W, H = 900, 330
    css = """
  .bld{transform-box:fill-box;transform-origin:50% 100%;transform:scaleY(0);animation:rise .9s cubic-bezier(.2,.9,.3,1.2) forwards}
  @keyframes rise{to{transform:scaleY(1)}}
  .win{animation:lit 4s steps(1) infinite}
  @keyframes lit{0%,100%{opacity:1}50%{opacity:.25}}
  .hook{animation:hook 3s ease-in-out infinite} @keyframes hook{50%{transform:translateY(10px)}}
"""
    o = [sheet(W, H, "SHEET 03 / 03  ·  DWG NO. AG-98-003",
               "ELEVATION: CITY OF COMMITS · ONE BUILDING PER WEEK, LAST 12 MONTHS", css)]
    weeks = s["weeks"]
    n = len(weeks)
    ground = 262
    x0, x1 = 62, 850
    step = (x1 - x0) / n
    bw = step * .78
    mx = max(c for _, c in weeks) or 1
    rnd = random.Random(7)
    peak_i = max(range(n), key=lambda i: weeks[i][1])
    o.append(f'<line x1="40" y1="{ground}" x2="{W-30}" y2="{ground}" stroke="{INK}" stroke-width="1.6"/>')
    o.append(f'<rect x="40" y="{ground}" width="{W-70}" height="7" fill="url(#hatch)" opacity=".5"/>')
    month_seen = set()
    for i, (d, c) in enumerate(weeks):
        x = x0 + i * step
        h = 4 if c == 0 else 10 + 170 * math.sqrt(c / mx)
        y = ground - h
        g = [f'<g class="bld" style="animation-delay:{i*0.025:.3f}s">']
        if c == 0:
            g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="url(#hatch)" stroke="{FAINT}" stroke-width=".6"/>')
        else:
            g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{BG}" stroke="{INK}" stroke-width="1"/>')
            if rnd.random() < .3 and h > 40:  # antenna
                g.append(f'<line x1="{x+bw/2:.1f}" y1="{y:.1f}" x2="{x+bw/2:.1f}" y2="{y-8:.1f}" stroke="{INK}" stroke-width=".8"/>')
            fy = y + 5
            while fy < ground - 6:
                for wx in (x + 2.5, x + bw / 2 + .8):
                    on = rnd.random() < min(.85, .25 + c / mx)
                    if on:
                        g.append(f'<rect x="{wx:.1f}" y="{fy:.1f}" width="{bw/2-3.3:.1f}" height="2.6" fill="{AMBER}" class="{"win" if rnd.random()<.08 else ""}" style="animation-delay:{rnd.random()*4:.1f}s"/>')
                fy += 6
        g.append("</g>")
        o.extend(g)
        dd = date.fromisoformat(d)
        if dd.day <= 7 and (dd.year, dd.month) not in month_seen:
            month_seen.add((dd.year, dd.month))
            o.append(f'<line x1="{x:.1f}" y1="{ground+7}" x2="{x:.1f}" y2="{ground+13}" stroke="{FAINT}" stroke-width=".8"/>'
                     f'<text x="{x:.1f}" y="{ground+24}" class="t7">{dd.strftime("%b").upper()}</text>')
    # crane on current week
    cx = x0 + (n - 1) * step + bw / 2
    lc, lc_c = weeks[-1][1], weeks[-1][1]
    ctop = 92
    o.append(f'<g stroke="{AMBER}" stroke-width="1" fill="none">'
             f'<line x1="{cx+6}" y1="{ground}" x2="{cx+6}" y2="{ctop}"/><line x1="{cx+12}" y1="{ground}" x2="{cx+12}" y2="{ctop}"/>'
             + "".join(f'<line x1="{cx+6}" y1="{yy}" x2="{cx+12}" y2="{yy+10}"/>' for yy in range(ctop, ground - 10, 10))
             + f'<line x1="{cx-70}" y1="{ctop}" x2="{cx+22}" y2="{ctop}"/><line x1="{cx-70}" y1="{ctop+6}" x2="{cx+12}" y2="{ctop+6}"/>'
             f'<line x1="{cx+9}" y1="{ctop-14}" x2="{cx-70}" y2="{ctop}"/><line x1="{cx+9}" y1="{ctop-14}" x2="{cx+22}" y2="{ctop}"/>'
             f'<g class="hook"><line x1="{cx-40}" y1="{ctop+6}" x2="{cx-40}" y2="{ctop+40}"/><rect x="{cx-46}" y="{ctop+40}" width="12" height="7" fill="{AMBER}"/></g></g>')
    o.append(f'<text x="{cx+18}" y="{ground-6}" class="t7" style="fill:{AMBER}" transform="rotate(-90 {cx+18} {ground-6})">THIS WEEK · BUILDING</text>')
    # peak callout
    px = x0 + peak_i * step + bw / 2
    ph = 10 + 170 * math.sqrt(weeks[peak_i][1] / mx)
    py = ground - ph
    left = px > 450
    lx = px - 250 if left else px + 40
    ty = max(80, py - 14)
    ax = lx + 170 if left else lx - 4
    o.append(f'<circle cx="{px:.1f}" cy="{py-4:.1f}" r="10" fill="none" stroke="{PENCIL}" stroke-width="1.3" stroke-dasharray="3 2"/>')
    o.append(f'<path d="M{ax:.1f} {ty-4:.1f} L{px + (-11 if left else 11):.1f} {py-6:.1f}" fill="none" stroke="{PENCIL}" stroke-width="1" marker-end="url(#arP)"/>')
    pk = date.fromisoformat(weeks[peak_i][0]).strftime("%d %b %Y").upper()
    o.append(f'<rect x="{lx-4:.1f}" y="{ty-14:.1f}" width="172" height="26" fill="{BG}" stroke="{PENCIL}" stroke-width=".6"/>')
    o.append(f'<text x="{lx:.1f}" y="{ty-3:.1f}" class="t9 b r">PEAK LOAD: {weeks[peak_i][1]} CONTRIB.</text>')
    o.append(f'<text x="{lx:.1f}" y="{ty+8:.1f}" class="t7" style="fill:{PENCIL}">WEEK OF {pk}</text>')
    # vertical dimension
    top_y = ground - 180
    o.append(f'<line x1="44" y1="{top_y}" x2="44" y2="{ground}" stroke="{INK}" stroke-width=".8" marker-start="url(#ar)" marker-end="url(#ar)"/>'
             f'<line x1="38" y1="{top_y}" x2="56" y2="{top_y}" class="lf"/>'
             f'<text x="36" y="{(top_y+ground)/2}" class="t7" transform="rotate(-90 36 {(top_y+ground)/2})" text-anchor="middle">MAX {mx} / WK</text>')
    o.append(f'<text x="{W-30}" y="{H-24}" text-anchor="end" class="t10 b">TOTAL LOAD: <tspan class="a">{s["year_total"]:,}</tspan> CONTRIBUTIONS · 12 MONTHS</text>')
    o.append(f'<text x="40" y="{H-24}" class="t7">HEIGHT ∝ √(WEEKLY CONTRIBUTIONS) · HATCHED = REST WEEK · REDRAWN DAILY</text>')
    o.append("</svg>")
    return "\n".join(o)


# ───────────────────────────── DETAILS ─────────────────────────────
def icon_faceify(cx, cy):
    rows = ["  .:-=+*#%@@%#*+=-:.  ", ":=+*#%@@@@@@@@%#*+=:", "=*#%@@@#*++*#@@@%#*=",
            "+#@@#*+=-::-=+*#@@#+", "*%@%*=:@@::@@:=*%@%*", "#@@#+-:........:-+#@", "#@@*=:.  -==-  .:=*@",
            "*@@#=:. .-==-. .:=#@", "+%@%*=:.:+**+:.:=*%@", "=#@@%*+=-====-=+*%@@", ":+#%@@%#*++++*#%@@%#",
            " :=*#%@@@@@@@@%#*=: ", "   .-=+*####*+=-.   "]
    out = [f'<clipPath id="fc"><ellipse cx="{cx}" cy="{cy}" rx="44" ry="52"/></clipPath><g clip-path="url(#fc)">']
    for i, r in enumerate(rows):
        out.append(f'<text x="{cx}" y="{cy-46+i*8}" text-anchor="middle" class="f" style="font-size:7.5px;letter-spacing:0">{escape(r)}</text>')
    out.append(f'</g><ellipse cx="{cx}" cy="{cy}" rx="44" ry="52" class="ln"/>')
    out.append(f'<circle cx="{cx-14}" cy="{cy-8}" r="3" fill="{AMBER}"><animate attributeName="cx" values="{cx-17};{cx-11};{cx-17}" dur="3s" repeatCount="indefinite"/></circle>'
               f'<circle cx="{cx+14}" cy="{cy-8}" r="3" fill="{AMBER}"><animate attributeName="cx" values="{cx+11};{cx+17};{cx+11}" dur="3s" repeatCount="indefinite"/></circle>')
    return "".join(out)


def icon_research(cx, cy):
    x, y = cx - 38, cy - 50
    out = [f'<path d="M{x} {y} h56 l20 20 v80 h-76z" fill="{BG}" class="ln"/><path d="M{x+56} {y} v20 h20" class="lf"/>']
    for i in range(4):
        out.append(f'<line x1="{x+8}" y1="{y+12+i*7}" x2="{x+(46 if i%2 else 40)}" y2="{y+12+i*7}" class="lf"/>')
    out.append(f'<polyline points="{x+10},{y+86} {x+22},{y+70} {x+34},{y+76} {x+48},{y+56} {x+64},{y+50}" fill="none" stroke="{AMBER}" stroke-width="1.5" stroke-dasharray="90" stroke-dashoffset="90"><animate attributeName="stroke-dashoffset" values="90;0;0" dur="4s" repeatCount="indefinite"/></polyline>')
    out.append(f'<line x1="{x+8}" y1="{y+90}" x2="{x+68}" y2="{y+90}" class="lf"/><line x1="{x+8}" y1="{y+46}" x2="{x+8}" y2="{y+90}" class="lf"/>')
    out.append(f'<circle cx="{x+70}" cy="{y+92}" r="13" fill="{BG}" class="ln"/><line x1="{x+79}" y1="{y+101}" x2="{x+90}" y2="{y+112}" stroke="{INK}" stroke-width="3"/>')
    return "".join(out)


def icon_hazard(cx, cy):
    out = []
    for i, (rx, ry) in enumerate([(52, 34), (42, 27), (32, 20), (22, 13), (12, 7)]):
        out.append(f'<path d="M{cx-rx} {cy+8} Q{cx-rx*.6} {cy+8-ry*1.4} {cx-3} {cy+8-ry*1.1} T{cx+rx} {cy+8} Q{cx} {cy+8+ry*.6} {cx-rx} {cy+8}z" '
                   f'fill="none" stroke="{INK if i % 2 == 0 else FAINT}" stroke-width="{1 if i % 2 == 0 else .7}"/>')
    out.append(f'<path d="M{cx+24} {cy-48} l16 28 h-32z" fill="{BG}" stroke="{PENCIL}" stroke-width="1.5"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path>'
               f'<text x="{cx+24}" y="{cy-24}" text-anchor="middle" class="t11 b r">!</text>')
    out.append(f'<path d="M{cx-52} {cy+40} q10 -6 20 0 t20 0 t20 0 t20 0 t20 0" fill="none" stroke="{AMBER}" stroke-width="1.2"/>')
    return "".join(out)


def icon_orbit(cx, cy):
    out = [f'<circle cx="{cx}" cy="{cy}" r="9" fill="{AMBER}"/>']
    for i, (r, dur) in enumerate([(22, 4), (36, 7), (50, 11)]):
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{r}" ry="{r*.42:.1f}" class="lf"/>')
        out.append(f'<g><circle cx="{cx+r}" cy="{cy}" r="{3+i}" fill="{INK}"/>'
                   f'<animateMotion dur="{dur}s" repeatCount="indefinite" path="M0 0 a{r} {r*.42:.1f} 0 1 0 -{2*r} 0 a{r} {r*.42:.1f} 0 1 0 {2*r} 0" /></g>')
    out.append(f'<line x1="{cx-56}" y1="{cy+40}" x2="{cx+56}" y2="{cy+40}" class="lf dash"/>')
    return "".join(out)


CARDS = [
    ("a", "DETAIL A", "FACEIFY", icon_faceify,
     ["PHOTO IN, LIVING ASCII PORTRAIT OUT.", "EYES FOLLOW YOUR CURSOR; RUNS 100%", "IN THE BROWSER, NOTHING UPLOADED."],
     "JS · CANVAS · ON-DEVICE ML"),
    ("b", "DETAIL B", "RESEARCH-ENGINE", icon_research,
     ["TOPIC IN, JOURNAL-STYLE PAPER OUT.", "PULLS DATA, READS THE LITERATURE,", "RUNS THE STATS, WRITES IT UP."],
     "PYTHON · OPENALEX · PANEL MODELS"),
    ("c", "DETAIL C", "HAZARD WATCH", icon_hazard,
     ["EARLY WARNING FOR THE DARJEELING", "HILLS: LANDSLIDE, FLOOD, GLOF AND", "QUAKE RISK ON A 3D MAP."],
     "3D TERRAIN · OPEN DATA · ALERTS"),
    ("d", "DETAIL D", "SOHOGI SPACE", icon_orbit,
     ["SPACE-LEARNING PLATFORM: LIVE 3D", "SOLAR SYSTEM, TONIGHT'S SKY AND", "SATELLITE TRACKING."],
     "FASTAPI · THREE.JS · D3"),
]


def card(letter, tag, name, icon, lines, stack):
    W, H = 440, 210
    o = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
{style()}{defs()}
<rect width="{W}" height="{H}" rx="6" fill="{BG}"/><rect width="{W}" height="{H}" fill="url(#g1)"/><rect width="{W}" height="{H}" fill="url(#g5)"/>
<rect x="6" y="6" width="{W-12}" height="{H-12}" class="ln"/>
<circle cx="80" cy="108" r="66" class="lf dash"/>
<text x="80" y="28" text-anchor="middle" class="t7">{tag} · SCALE 2:1</text>"""]
    o.append(icon(80, 110))
    o.append(f'<line x1="160" y1="20" x2="160" y2="{H-20}" class="lf"/>')
    o.append(f'<text x="176" y="40" class="t7">{tag}</text>')
    o.append(f'<text x="176" y="62" class="t16">{escape(name)}</text>')
    o.append(f'<line x1="176" y1="72" x2="{W-24}" y2="72" class="lf"/>')
    for i, ln in enumerate(lines):
        o.append(f'<text x="176" y="{94+i*15}" class="t9">{escape(ln)}</text>')
    o.append(f'<rect x="176" y="148" width="{W-200}" height="22" class="lf dash"/>')
    o.append(f'<text x="184" y="163" class="t9 a b">{escape(stack)}</text>')
    o.append(f'<text x="{W-24}" y="{H-20}" text-anchor="end" class="t7">CLICK TO OPEN ↗</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    token = os.environ.get("GH_TOKEN")
    s = sample() if ("--sample" in sys.argv or not token) else fetch(token)
    os.makedirs(ASSETS, exist_ok=True)
    out = {"bp-title.svg": title_sheet(s), "bp-spec.svg": spec_sheet(s), "bp-skyline.svg": skyline_sheet(s)}
    for letter, tag, name, icon, lines, stack in CARDS:
        out[f"bp-card-{letter}.svg"] = card(letter, tag, name, icon, lines, stack)
    for fn, svg in out.items():
        with open(os.path.join(ASSETS, fn), "w", encoding="utf-8") as f:
            f.write(svg)
        print("wrote", fn)


if __name__ == "__main__":
    main()
