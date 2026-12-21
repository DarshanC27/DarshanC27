"""Forge the profile storm.

Reads the last year of GitHub contributions and draws an animated SVG:
a hammer in the clouds calls lightning down onto the strongest days of the year.
The bolts are generated fresh from a seed made of the date and the data,
so every day's storm is different and belongs to this profile alone.

Standard library only. Usage:
    GITHUB_TOKEN=... python storm/forge.py <login> <output.svg>
"""

import datetime as dt
import hashlib
import json
import math
import os
import random
import sys
import urllib.request

W, H = 1200, 548
HS = 1.3  # hammer scale
CYCLE = 12.0  # seconds for one full round of strikes

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel weekday } }
      }
    }
  }
}"""

LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
         "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
CELL_FILL = ["#0c1424", "#11335f", "#1d63a8", "#47b6ec", "#e6f7ff"]


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-storm"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


# ---------------------------------------------------------------- lightning

def bolt_points(rng, x1, y1, x2, y2, depth, spread):
    """Midpoint displacement: a jagged path from (x1,y1) to (x2,y2)."""
    pts = [(x1, y1), (x2, y2)]
    for d in range(depth):
        out = [pts[0]]
        amp = spread / (1.75 ** d)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            dx, dy = bx - ax, by - ay
            ln = math.hypot(dx, dy) or 1
            off = rng.uniform(-amp, amp)
            out += [(mx - dy / ln * off, my + dx / ln * off), (bx, by)]
        pts = out
    return pts


def path_d(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def bolt_svg(rng, x1, y1, x2, y2, spread, width):
    main = bolt_points(rng, x1, y1, x2, y2, 6, spread)
    parts = [path_d(main)]
    for _ in range(rng.randint(1, 3)):  # branches
        i = rng.randint(len(main) // 5, len(main) * 3 // 4)
        bx, by = main[i]
        ang = math.atan2(y2 - y1, x2 - x1) + rng.choice([-1, 1]) * rng.uniform(0.35, 0.9)
        ln = math.hypot(x2 - x1, y2 - y1) * rng.uniform(0.15, 0.35)
        parts.append(path_d(bolt_points(rng, bx, by, bx + math.cos(ang) * ln,
                                        by + math.sin(ang) * ln, 4, spread * 0.4)))
    d = " ".join(parts)
    return (f'<path d="{d}" stroke="#4fc3f7" stroke-width="{width * 6}" opacity=".7" filter="url(#blur)"/>'
            f'<path d="{d}" stroke="#d9f4ff" stroke-width="{width * 2.4}"/>'
            f'<path d="{d}" stroke="#ffffff" stroke-width="{width * 1.0}"/>')


def arc_frames(rng, pts, frames=6):
    """Crackling arcs: the same endpoints, a new jagged middle each frame."""
    (x1, y1), (x2, y2) = pts
    return ";".join(path_d(bolt_points(rng, x1, y1, x2, y2, 3, 14)) for _ in range(frames))


# ---------------------------------------------------------------- runes (drawn, so no font is needed)

def rune(kind, x, y, s, cls):
    p = {
        "thurisaz": f"M{x},{y} V{y + s} M{x},{y + s * .25} L{x + s * .45},{y + s * .5} L{x},{y + s * .75}",
        "othala": f"M{x},{y} L{x + s * .35},{y + s * .35} L{x},{y + s * .7} L{x - s * .35},{y + s * .35} Z "
                  f"M{x - s * .2},{y + s * .55} L{x - s * .45},{y + s} M{x + s * .2},{y + s * .55} L{x + s * .45},{y + s}",
        "raido": f"M{x},{y} V{y + s} M{x},{y} L{x + s * .4},{y + s * .22} L{x},{y + s * .45} L{x + s * .45},{y + s}",
    }[kind]
    return f'<path d="{p}" class="{cls}"/>'


def thor(x, y, s, cls, gap):
    return (rune("thurisaz", x, y, s, cls) + rune("othala", x + gap + s * .1, y, s, cls)
            + rune("raido", x + gap * 2, y, s, cls))


# ---------------------------------------------------------------- the hammer

def hammer(cx, cy):
    """A Thor's hammer in the shape of Viking-age amulets: flared head, short shaft, ring."""
    head = ("M-74,-6 Q-46,2 -24,-2 L24,-2 Q46,2 74,-6 L66,34 Q44,24 20,27 "
            "L-20,27 Q-44,24 -66,34 Z")
    dots = "".join(f'<circle cx="{x}" cy="{yy}" r="2.2" fill="#f5c518"/>'
                   for x in range(-56, 60, 14) for yy in (6,) if abs(x) > 12)
    dots += "".join(f'<circle cx="{x}" cy="20" r="1.6" fill="#f5c518" opacity=".8"/>'
                    for x in (-52, -38, 38, 52))
    wraps = "".join(f'<line x1="-9" y1="{yy}" x2="9" y2="{yy + 6}" stroke="#2a1a10" stroke-width="2.4"/>'
                    for yy in range(34, 104, 8))
    knot = ('<path d="M0,4 V22 M0,8 L7,13 L0,18" stroke="#f5c518" stroke-width="2.4" fill="none" '
            'stroke-linecap="round" stroke-linejoin="round"/>')
    return f"""
<g transform="translate({cx},{cy}) scale({HS})">
  <g class="hover">
    <path d="{head}" fill="#4fc3f7" opacity=".45" filter="url(#blurBig)" class="aura"/>
    <ellipse cx="0" cy="12" rx="110" ry="60" fill="#8fdcff" opacity="0" filter="url(#blurBig)" class="charge"/>
    <rect x="-10" y="27" width="20" height="82" rx="4" fill="#4fc3f7" opacity=".3" filter="url(#blurBig)" class="aura"/>
    <rect x="-9" y="27" width="18" height="80" rx="3" fill="url(#leather)"/>
    {wraps}
    <rect x="-12" y="104" width="24" height="9" rx="3" fill="url(#iron)" stroke="#f5c518" stroke-width="1"/>
    <circle cx="0" cy="124" r="10" fill="none" stroke="url(#iron)" stroke-width="5"/>
    <circle cx="0" cy="124" r="10" fill="none" stroke="#f5c518" stroke-width="1" opacity=".7"/>
    <path d="{head}" fill="url(#iron)" stroke="#f5c518" stroke-width="1.6"/>
    <path d="M-62,4 Q-44,10 -22,8 L22,8 Q44,10 62,4" stroke="#0b1220" stroke-width="1" fill="none" opacity=".6"/>
    {dots}
    {knot}
  </g>
</g>"""


# ---------------------------------------------------------------- build

def build(login, cal, today):
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    total = cal["totalContributions"]
    seed = hashlib.sha256(f"{login}|{today}|{total}|{len(days)}".encode()).hexdigest()
    rng = random.Random(seed)

    # grid geometry: 53 weeks x 7 days
    cols = len(cal["weeks"])
    cell, gap = 14, 3.6
    gw = cols * (cell + gap) - gap
    gx, gy = (W - gw) / 2, 362
    pos = {}
    cells = []
    for c, wk in enumerate(cal["weeks"]):
        for d in wk["contributionDays"]:
            x = gx + c * (cell + gap)
            y = gy + d["weekday"] * (cell + gap)
            pos[d["date"]] = (x + cell / 2, y + cell / 2)
            lvl = LEVEL.get(d["contributionLevel"], 0)
            glow = ' filter="url(#cellGlow)"' if lvl >= 3 else ""
            cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" '
                         f'fill="{CELL_FILL[lvl]}"{glow}><title>{d["date"]}: {d["contributionCount"]}</title></rect>')

    active = sorted((d for d in days if d["contributionCount"] > 0),
                    key=lambda d: d["contributionCount"], reverse=True)
    targets = active[:9] or [rng.choice(days)]
    rng.shuffle(targets)
    best = max(days, key=lambda d: d["contributionCount"])

    hx, hy = W / 2, 46          # hammer anchor
    ring = (hx, hy + 134 * HS)  # bolts leave from the ring
    strikes, flashes, flares = [], [], []
    peaks = []
    for i, t in enumerate(targets):
        delay = round(i * CYCLE / len(targets) + rng.uniform(0, 0.4), 2)
        peaks.append(delay / CYCLE * 100)
        tx, ty = pos[t["date"]]
        sky = bolt_svg(rng, hx + rng.uniform(-160, 160), -10, hx + rng.uniform(-30, 30), hy - 4, 30, 1.3)
        down = bolt_svg(rng, ring[0], ring[1], tx, ty, 46, 1.8)
        strikes.append(f'<g class="strike" style="animation-delay:{delay}s" fill="none" '
                       f'stroke-linecap="round" stroke-linejoin="round">{sky}{down}</g>')
        flashes.append(f'<rect width="{W}" height="{H}" fill="#cdeeff" class="sky" style="animation-delay:{delay}s"/>')
        flares.append(f'<g style="animation-delay:{delay}s" class="flare"><circle cx="{tx:.1f}" cy="{ty:.1f}" r="11" '
                      f'fill="#f5c518" filter="url(#blur)"/><circle cx="{tx:.1f}" cy="{ty:.1f}" r="5" fill="#fff"/></g>'
                      f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="8" fill="none" stroke="#bfeaff" stroke-width="2" '
                      f'class="wave" style="animation-delay:{delay}s"/>')

    # crackling arcs around the hammer head
    arcs = []
    for _ in range(6):
        a = (hx + rng.uniform(-90, -25), hy + rng.uniform(-6, 38))
        b = (hx + rng.uniform(25, 90), hy + rng.uniform(-6, 38))
        if rng.random() < .5:
            a, b = (hx + rng.uniform(-70, 70), hy - 4), (hx + rng.uniform(-90, 90), hy - rng.uniform(26, 52))
        dur = rng.uniform(0.35, 0.7)
        arcs.append(f'<path stroke="#bfeaff" stroke-width="1.3" fill="none" filter="url(#glow)" opacity=".9">'
                    f'<animate attributeName="d" values="{arc_frames(rng, (a, b))}" dur="{dur:.2f}s" '
                    f'calcMode="discrete" repeatCount="indefinite"/></path>')

    # rain
    rain = []
    for _ in range(90):
        x = rng.uniform(-60, W + 60)
        y = rng.uniform(-H, 0)
        ln = rng.uniform(10, 24)
        dur = rng.uniform(0.7, 1.4)
        rain.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x - ln * .35:.0f}" y2="{y + ln:.0f}" class="rain" '
                    f'style="animation-duration:{dur:.2f}s;animation-delay:-{rng.uniform(0, 2):.2f}s"/>')

    # clouds
    def cloud_band(n, ymax, op, dur, dx):
        blobs = "".join(f'<ellipse cx="{rng.uniform(-100, W + 100):.0f}" cy="{rng.uniform(-30, ymax):.0f}" '
                        f'rx="{rng.uniform(90, 220):.0f}" ry="{rng.uniform(28, 60):.0f}"/>' for _ in range(n))
        return (f'<g fill="#02040a" opacity="{op}"><g>{blobs}<animateTransform attributeName="transform" '
                f'type="translate" values="0 0;{dx} 0;0 0" dur="{dur}s" repeatCount="indefinite"/></g></g>')

    clouds = cloud_band(10, 40, .55, 70, 60) + cloud_band(8, 70, .35, 95, -80)

    # name lights up on every strike
    kf = ["0%{fill:#e9f2ff}"]
    for p in sorted(peaks):
        kf.append(f"{max(p - .01, 0):.2f}%{{fill:#e9f2ff}}{p + .4:.2f}%{{fill:#ffffff;filter:url(#glow)}}"
                  f"{p + 3:.2f}%{{fill:#e9f2ff}}")
    kf.append("100%{fill:#e9f2ff}")
    name_kf = "@keyframes lit{" + "".join(kf) + "}"
    ck = ["0%{opacity:0}"]
    for p in sorted(peaks):
        ck.append(f"{max(p - 6, 0):.2f}%{{opacity:0}}{max(p - .2, 0):.2f}%{{opacity:.75}}"
                  f"{p + .6:.2f}%{{opacity:1}}{p + 4:.2f}%{{opacity:0}}")
    ck.append("100%{opacity:0}")
    name_kf += "@keyframes charge{" + "".join(ck) + "}"

    best_date = dt.date.fromisoformat(best["date"]).strftime("%d %b %Y")
    forged = dt.date.fromisoformat(today).strftime("%d %b %Y")

    css = f"""
.strike{{opacity:0;animation:strike {CYCLE}s infinite}}
.sky{{opacity:0;animation:sky {CYCLE}s infinite}}
.flare{{opacity:0;animation:flare {CYCLE}s infinite}}
.rain{{stroke:#7fb6e6;stroke-width:1;opacity:.28;animation:fall 1s linear infinite}}
.hover{{animation:hover 4.2s ease-in-out infinite}}
.aura{{animation:aura 1.6s ease-in-out infinite}}
.charge{{animation:charge {CYCLE}s infinite}}
.wave{{opacity:0;transform-box:fill-box;transform-origin:center;animation:wave {CYCLE}s infinite}}
.name{{font:700 58px Georgia,'Times New Roman',serif;letter-spacing:13px;fill:#e9f2ff;
       paint-order:stroke;stroke:#03050c;stroke-width:6px;animation:lit {CYCLE}s infinite}}
.sub{{font:400 17px 'Segoe UI',Helvetica,Arial,sans-serif;letter-spacing:2.6px;fill:#9fc4e8;
      paint-order:stroke;stroke:#03050c;stroke-width:4px}}
.stat{{font:400 14px 'Segoe UI',Helvetica,Arial,sans-serif;letter-spacing:1px;fill:#8fb0d4}}
.stat b{{fill:#f5c518;font-weight:700}}
.rn{{fill:none;stroke:#4fc3f7;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;opacity:.5;
     animation:aura 3s ease-in-out infinite}}
@keyframes strike{{0%{{opacity:0}}.5%{{opacity:1}}1.2%{{opacity:.2}}2%{{opacity:1}}3%{{opacity:.35}}4%{{opacity:1}}9%{{opacity:0}}100%{{opacity:0}}}}
@keyframes wave{{0%{{opacity:0;transform:scale(.3)}}.8%{{opacity:1;transform:scale(.6)}}9%{{opacity:0;transform:scale(5)}}100%{{opacity:0;transform:scale(5)}}}}
@keyframes sky{{0%{{opacity:0}}.5%{{opacity:.22}}1.2%{{opacity:0}}2%{{opacity:.15}}4%{{opacity:.08}}6%{{opacity:0}}100%{{opacity:0}}}}
@keyframes flare{{0%{{opacity:0}}.8%{{opacity:1}}9%{{opacity:0}}100%{{opacity:0}}}}
@keyframes fall{{to{{transform:translate(-200px,{H + 40}px)}}}}
@keyframes hover{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-7px)}}}}
@keyframes aura{{0%,100%{{opacity:.35}}50%{{opacity:.8}}}}
{name_kf}
"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"
  aria-label="{login}: a storm forged from {total} GitHub contributions. Lightning strikes the strongest days of the year.">
<title>The storm of {login}: forged {forged} from {total} contributions</title>
<defs>
  <linearGradient id="skyG" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#03050c"/><stop offset=".5" stop-color="#091530"/><stop offset="1" stop-color="#0f2a5c"/>
  </linearGradient>
  <radialGradient id="halo" cx=".5" cy=".18" r=".45">
    <stop offset="0" stop-color="#4fc3f7" stop-opacity=".25"/><stop offset="1" stop-color="#4fc3f7" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="iron" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#dbe4ee"/><stop offset=".45" stop-color="#8794a6"/><stop offset="1" stop-color="#3a4454"/>
  </linearGradient>
  <linearGradient id="leather" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#3b2416"/><stop offset=".5" stop-color="#7a4b2c"/><stop offset="1" stop-color="#3b2416"/>
  </linearGradient>
  <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
  <filter id="blurBig" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10"/></filter>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="cellGlow" x="-60%" y="-60%" width="220%" height="220%">
    <feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <style>{css}</style>
</defs>

<rect width="{W}" height="{H}" fill="url(#skyG)"/>
<rect width="{W}" height="{H}" fill="url(#halo)"/>
{''.join(flashes)}
{clouds}
<g>{''.join(rain)}</g>
{''.join(strikes)}
{hammer(hx, hy)}
{''.join(arcs)}

<text x="{W / 2}" y="280" text-anchor="middle" class="name">DARSHAN CHABBI</text>
<text x="{W / 2}" y="316" text-anchor="middle" class="sub">CO-FOUNDER @ QUANTUM READY  ·  AI &amp; LLM SECURITY  ·  POST-QUANTUM READINESS</text>

<g>{''.join(cells)}</g>
{''.join(flares)}

<text x="{W / 2}" y="522" text-anchor="middle" class="stat"><tspan fill="#f5c518" font-weight="700">{total:,}</tspan> contributions summoned this year  ·  mightiest storm <tspan fill="#f5c518" font-weight="700">{best_date}</tspan> ({best['contributionCount']} strikes)  ·  forged {forged}, never the same twice</text>

{thor(46, 492, 26, "rn", 22)}
{thor(W - 96, 492, 26, "rn", 22)}
</svg>
"""


def main():
    login, out = sys.argv[1], sys.argv[2]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")
    cal = fetch(login, token)
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(build(login, cal, today))
    print(f"forged {out}: {cal['totalContributions']} contributions")


if __name__ == "__main__":
    main()
