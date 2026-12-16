"""Arte do perfil, feita do zero: calendário de contribuições em 3D e a cobrinha que come os commits.

Lê o calendário pela API GraphQL do GitHub e grava, na pasta de saída:
  contrib-3d-light.svg, contrib-3d-dark.svg, snake-light.svg, snake-dark.svg

Uso: python3 scripts/profile_art.py <usuario> <pasta_saida>        (lê GITHUB_TOKEN do ambiente)
     python3 scripts/profile_art.py --json dados.json <pasta_saida>  (teste local)
"""
import json, math, os, sys, urllib.request
from datetime import date

FONT = ("-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Inter Display', Inter, "
        "'Segoe UI Variable Display', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif")

# Um acento só: o azul da foto de perfil (#3E44DA), mais neutros.
T = {
    "light": dict(ink="#1D1D1F", ink2="#6E6E73", ink3="#86868B", tile="#F5F5F7", hair="#D2D2D7",
                  a="#3E44DA", shadow="#1D1D1F", shadow_op=0.10,
                  lv=["#E3E3E8", "#C9CBF4", "#959AEC", "#6168E2", "#3E44DA"]),
    "dark": dict(ink="#F5F5F7", ink2="#A1A1A6", ink3="#7D7D84", tile="#151B23", hair="#30363D",
                 a="#7378F0", shadow="#000000", shadow_op=0.45,
                 lv=["#232B36", "#2A2F72", "#3A40A8", "#565CDC", "#7378F0"]),
}
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


# ---------------------------------------------------------------- dados
def fetch(user):
    q = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions "
         "weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}")
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": q, "variables": {"u": user}}).encode(),
                                 headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"],
                                          "Content-Type": "application/json", "User-Agent": "profile-art"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["weekday"], d["contributionCount"], LEVEL.get(d["contributionLevel"], 0))
              for d in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks


def stats(weeks):
    days = [d for w in weeks for d in w]
    ativos = sum(1 for d in days if d[2] > 0)
    seq, i = 0, len(days) - 1
    if i >= 0 and days[i][2] == 0: i -= 1          # o dia de hoje ainda pode não ter commit
    while i >= 0 and days[i][2] > 0: seq += 1; i -= 1
    best = max(days, key=lambda d: d[2])
    return ativos, seq, best


# ---------------------------------------------------------------- utilidades
def num(n): return f"{n:,}".replace(",", ".")
def plural(n, s, p): return f"{num(n)} {s if n == 1 else p}"


def text(x, y, s, size, fill, weight=400, anchor="start", ls=None, op=None):
    l = f' letter-spacing="{ls}"' if ls is not None else ""
    o = f' opacity="{op}"' if op is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{l}{o}>{s}</text>')


def squircle(x, y, w, h, r, n=5.0, steps=24):
    """Retângulo com cantos superelípticos (continuidade G2, como no iOS)."""
    r = min(r, w / 2, h / 2)
    def corner(cx, cy, a0, a1):
        out = []
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            c, s = math.cos(t), math.sin(t)
            out.append((cx + r * math.copysign(abs(c) ** (2 / n), c), cy + r * math.copysign(abs(s) ** (2 / n), s)))
        return out
    P = (corner(x + w - r, y + r, -math.pi / 2, 0) + corner(x + w - r, y + h - r, 0, math.pi / 2) +
         corner(x + r, y + h - r, math.pi / 2, math.pi) + corner(x + r, y + r, math.pi, 3 * math.pi / 2))
    return "M%.1f %.1f" % P[0] + "".join("L%.1f %.1f" % p for p in P[1:]) + "Z"


def shade(hexc, k):
    """Escurece (k<0) ou clareia (k>0) uma cor."""
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    f = (lambda c: c + (255 - c) * k) if k > 0 else (lambda c: c * (1 + k))
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(f(c)))) for c in (r, g, b))


def wrap_svg(W, H, alt, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{alt}">\n<title>{alt}</title>\n<defs>{defs}</defs>\n<g font-family="{FONT}">\n'
            + "\n".join(body) + "\n</g>\n</svg>\n")


# ---------------------------------------------------------------- 3D
def city(total, weeks, t):
    W, H = 1000, 500
    ux, uy, vx, vy = 15.2, 3.3, -9.6, 5.6          # eixos: semanas e dias da semana
    Ox, Oy = 136, 236
    nweeks = len(weeks)
    peak = max([d[2] for w in weeks for d in w] + [1])
    ativos, seq, best = stats(weeks)

    def P(a, b, h): return (Ox + a * ux + b * vx, Oy + a * uy + b * vy - h)
    def poly(pts): return "M" + " L".join("%.1f %.1f" % p for p in pts) + "Z"

    body = [f'<path d="{squircle(0, 0, W, H, 44)}" fill="{t["tile"]}"/>']
    # sombra suave sob o tabuleiro
    floor = [P(0, 0, 0), P(nweeks, 0, 0), P(nweeks, 7, 0), P(0, 7, 0)]
    body.append(f'<path d="{poly([(x, y + 10) for x, y in floor])}" fill="{t["shadow"]}" '
                f'opacity="{t["shadow_op"]}" filter="url(#soft)"/>')

    cells = []
    for wi, w in enumerate(weeks):
        for (dt, wd, c, lv) in w:
            cells.append((wi, wd, c, lv, dt))
    cells.sort(key=lambda z: (z[0] + z[1], z[1]))   # de trás para frente
    last_dt = max(z[4] for z in cells)
    g = 0.11
    for wi, wd, c, lv, dt in cells:
        h = 2.2 if c == 0 else 7 + 78 * (c / peak) ** 0.62
        col = t["lv"][lv]
        w0, w1, d0, d1 = wi + g, wi + 1 - g, wd + g, wd + 1 - g
        faces = [
            (lambda hh: [P(w0, d1, 0), P(w1, d1, 0), P(w1, d1, hh), P(w0, d1, hh)], shade(col, -0.30 if lv else -0.10)),
            (lambda hh: [P(w1, d0, 0), P(w1, d1, 0), P(w1, d1, hh), P(w1, d0, hh)], shade(col, -0.16 if lv else -0.05)),
            (lambda hh: [P(w0, d0, hh), P(w1, d0, hh), P(w1, d1, hh), P(w0, d1, hh)], shade(col, 0.10) if lv else col),
        ]
        if c == 0:
            body.append("".join(f'<path d="{poly(f(h))}" fill="{fc}"/>' for f, fc in faces))
            continue
        t0 = 0.25 + wi * 0.028 + wd * 0.012
        dur = t0 + 1.25
        kt = f"0;{t0 / dur:.4f};1"
        parts = []
        for f, fc in faces:
            flat, full = poly(f(0.01)), poly(f(h))
            parts.append(f'<path d="{full}" fill="{fc}"><animate attributeName="d" values="{flat};{flat};{full}" '
                         f'keyTimes="{kt}" dur="{dur:.2f}s" calcMode="spline" '
                         f'keySplines="0 0 1 1;.2 .9 .3 1" fill="freeze"/></path>')
        body.append("".join(parts))
        if dt == last_dt:                            # hoje: um brilho discreto que respira
            top = poly(faces[2][0](h))
            body.append(f'<path d="{top}" fill="none" stroke="#FFFFFF" stroke-width="1.6" opacity="0">'
                        f'<animate attributeName="opacity" values="0;.9;0" dur="2.6s" begin="{dur:.2f}s" '
                        f'repeatCount="indefinite"/></path>')

    # textos
    body += [text(56, 72, "Contribuições no último ano", 18, t["ink2"], 500),
             text(56, 140, num(total), 64, t["ink"], 700, ls=-2)]
    sx = 944
    for i, (lab, val) in enumerate([("Sequência atual", plural(seq, "dia", "dias")),
                                    ("Dias com commit", num(ativos)),
                                    ("Melhor dia", plural(best[2], "commit", "commits"))]):
        y = 72 + i * 70
        body += [text(sx, y, lab, 15, t["ink3"], 500, "end"), text(sx, y + 34, val, 28, t["ink"], 600, "end", -0.6)]
    # legenda
    lx, ly = 56, H - 46
    body.append(text(lx, ly + 11, "Menos", 14, t["ink3"], 500))
    for i in range(5):
        body.append(f'<rect x="{lx + 54 + i * 20}" y="{ly}" width="14" height="14" rx="4.5" fill="{t["lv"][i]}"/>')
    body.append(text(lx + 54 + 5 * 20 + 4, ly + 11, "Mais", 14, t["ink3"], 500))

    defs = '<filter id="soft" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="10"/></filter>'
    alt = (f"Calendário de contribuições em 3D: {num(total)} contribuições no último ano, {num(ativos)} dias com "
           f"commit, sequência atual de {plural(seq, 'dia', 'dias')}.")
    return wrap_svg(W, H, alt, defs, body)


# ---------------------------------------------------------------- cobrinha
def snake(total, weeks, t):
    W, H = 1000, 214
    p, cs = 16.4, 12.0
    nweeks = len(weeks)
    gx = (W - (nweeks * p - (p - cs))) / 2
    gy = 72
    speed, lead = 330.0, 170.0
    nseg, gap = 14, 7.0

    def ctr(wi, wd): return (gx + wi * p + cs / 2, gy + wd * p + cs / 2)

    grid = {}
    for wi, w in enumerate(weeks):
        for (dt, wd, c, lv) in w:
            grid[(wi, wd)] = (c, lv, dt)
    order = []
    for wi in range(nweeks):
        rng = range(7) if wi % 2 == 0 else range(6, -1, -1)
        order += [(wi, wd) for wd in rng if (wi, wd) in grid]
    pts = [(ctr(*order[0])[0] - lead, ctr(*order[0])[1])] + [ctr(*k) for k in order]
    pts.append((pts[-1][0] + lead + 40, pts[-1][1]))
    cum = [0.0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    L = cum[-1]
    dur = L / speed
    path = "M" + " L".join("%.1f %.1f" % q for q in pts)

    body = [f'<path d="{squircle(0, 0, W, H, 40)}" fill="{t["tile"]}"/>']
    # meses
    last = -99
    for wi, w in enumerate(weeks):
        d0 = date.fromisoformat(w[0][0])
        if (wi == 0 and d0.day <= 7) or (wi > 0 and d0.month != date.fromisoformat(weeks[wi - 1][0][0]).month):
            x = gx + wi * p
            if x - last > 44:
                body.append(text(x, gy - 18, MESES[d0.month - 1], 13, t["ink3"], 500)); last = x
    # células
    empty = t["lv"][0]
    for i, k in enumerate(order):
        c, lv, dt = grid[k]
        x, y = gx + k[0] * p, gy + k[1] * p
        col = t["lv"][lv]
        if lv == 0:
            body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{cs}" rx="3.8" fill="{col}"/>')
            continue
        te = cum[i + 1] / L
        body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{cs}" rx="3.8" fill="{col}">'
                    f'<animate attributeName="fill" values="{col};{col};{empty};{empty};{col}" '
                    f'keyTimes="0;{te:.4f};{min(te + 0.004, 0.97):.4f};0.975;1" dur="{dur:.2f}s" '
                    f'repeatCount="indefinite"/></rect>')
    # a cobrinha
    segs = []
    for s in range(nseg - 1, -1, -1):
        r = 6.6 - 2.8 * s / (nseg - 1)
        lag = s * gap / speed
        fill = t["a"]
        op = 1 - 0.35 * s / (nseg - 1)
        segs.append(f'<circle r="{r:.2f}" cx="0" cy="0" fill="{fill}" opacity="{op:.2f}">'
                    f'<animateMotion path="{path}" dur="{dur:.2f}s" begin="{lag:.3f}s" repeatCount="indefinite" '
                    f'calcMode="paced"/></circle>')
    body.append('<g clip-path="url(#card)"><g filter="url(#glow)">' + "".join(segs) + '</g></g>')

    defs = (f'<clipPath id="card"><path d="{squircle(0, 0, W, H, 40)}"/></clipPath>'
            f'<filter id="glow" x="-20%" y="-50%" width="140%" height="200%">'
            f'<feDropShadow dx="0" dy="0" stdDeviation="3.2" flood-color="{t["a"]}" flood-opacity=".45"/></filter>')
    alt = f"Cobrinha percorrendo meu calendário de contribuições e comendo os {num(total)} commits do último ano."
    return wrap_svg(W, H, alt, defs, body)


if __name__ == "__main__":
    if sys.argv[1] == "--json":
        data = json.load(open(sys.argv[2])); total, weeks = data["total"], data["weeks"]; out = sys.argv[3]
    else:
        total, weeks = fetch(sys.argv[1]); out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for name, t in T.items():
        open(os.path.join(out, f"contrib-3d-{name}.svg"), "w").write(city(total, weeks, t))
        open(os.path.join(out, f"snake-{name}.svg"), "w").write(snake(total, weeks, t))
    print("ok", total)
