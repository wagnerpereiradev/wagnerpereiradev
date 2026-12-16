"""Gera o cartão de atividade (claro e escuro) a partir do calendário de contribuições do GitHub.

Uso: python3 scripts/activity.py <usuario> <pasta_saida>   (lê GITHUB_TOKEN do ambiente)
     python3 scripts/activity.py --json dados.json <pasta_saida>   (teste local)
"""
import json, math, os, sys, urllib.request
from datetime import date, timedelta

FONT = ("-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Inter Display', Inter, "
        "'Segoe UI Variable Display', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif")
T = {
    "light": dict(ink="#1D1D1F", ink2="#6E6E73", ink3="#86868B", tile="#F5F5F7", hair="#D2D2D7",
                  accent="#0071E3", accent2="#5E5CE6", green="#34C759"),
    "dark": dict(ink="#F5F5F7", ink2="#A1A1A6", ink3="#7D7D84", tile="#151B23", hair="#30363D",
                 accent="#2997FF", accent2="#7D7AFF", green="#30D158"),
}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def fetch(user):
    q = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
         "totalContributions weeks{contributionDays{date contributionCount}}}}}}")
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": q, "variables": {"u": user}}).encode(),
                                 headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"],
                                          "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days


def squircle(x, y, w, h, r, n=5.0, steps=24):
    r = min(r, w / 2, h / 2)
    def corner(cx, cy, a0, a1):
        pts = []
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            c, s = math.cos(t), math.sin(t)
            pts.append((cx + r * math.copysign(abs(c) ** (2 / n), c), cy + r * math.copysign(abs(s) ** (2 / n), s)))
        return pts
    P = (corner(x + w - r, y + r, -math.pi / 2, 0) + corner(x + w - r, y + h - r, 0, math.pi / 2) +
         corner(x + r, y + h - r, math.pi / 2, math.pi) + corner(x + r, y + r, math.pi, 3 * math.pi / 2))
    return "M%.1f %.1f" % P[0] + "".join("L%.1f %.1f" % p for p in P[1:]) + "Z"


def smooth(pts):
    """Curva suave (Catmull-Rom monotônica o bastante para um gráfico)."""
    d = "M%.1f %.1f" % pts[0]
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        lo, hi = min(p1[1], p2[1]), max(p1[1], p2[1])
        c1 = (c1[0], min(max(c1[1], lo), hi)); c2 = (c2[0], min(max(c2[1], lo), hi))
        d += " C%.1f %.1f %.1f %.1f %.1f %.1f" % (*c1, *c2, *p2)
    return d


def num(n):
    return f"{n:,}".replace(",", ".")


def text(x, y, s, size, fill, weight=400, anchor="start", ls=None):
    l = f' letter-spacing="{ls}"' if ls is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{l}>{s}</text>')


def card(total, days, t, today):
    days = [(date.fromisoformat(d), c) for d, c in days if date.fromisoformat(d) <= today]
    ativos = sum(1 for _, c in days if c > 0)
    seq, i = 0, len(days) - 1
    if i >= 0 and days[i][1] == 0: i -= 1            # hoje ainda pode não ter commit
    while i >= 0 and days[i][1] > 0: seq += 1; i -= 1
    # semanas (domingo a sábado), como no calendário do GitHub
    weeks = []
    for d, c in days:
        if not weeks or d.weekday() == 6: weeks.append([d, 0])
        weeks[-1][1] += c
    vals = [w[1] for w in weeks]
    W, H = 1000, 392
    x0, x1, y0, y1 = 56, 944, 214, 318
    top = max(max(vals), 1)
    n = len(vals)
    pts = [(x0 + (x1 - x0) * k / max(n - 1, 1), y1 - (y1 - y0) * v / top) for k, v in enumerate(vals)]
    line = smooth(pts)
    area = line + f" L{x1:.1f} {y1:.1f} L{x0:.1f} {y1:.1f}Z"
    b = [f'<path d="{squircle(0, 0, W, H, 40)}" fill="{t["tile"]}"/>',
         text(56, 70, "Contribuições no último ano", 18, t["ink2"], 500),
         text(56, 140, num(total), 64, t["ink"], 700, ls=-2),
         text(944, 70, "Sequência atual", 16, t["ink3"], 500, "end"),
         text(944, 108, f"{seq} {'dia' if seq == 1 else 'dias'}", 30, t["ink"], 600, "end", -0.6),
         text(944, 146, "Dias com commit", 16, t["ink3"], 500, "end"),
         text(944, 184, num(ativos), 30, t["ink"], 600, "end", -0.6)]
    # linhas-guia discretas
    for k in range(3):
        yy = y1 - (y1 - y0) * k / 2
        b.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" stroke="{t["hair"]}" '
                 f'stroke-width="1" stroke-dasharray="{"0" if k == 0 else "2 6"}" opacity="{1 if k == 0 else .7}"/>')
    b.append(f'<path d="{area}" fill="url(#ga)" opacity="0">'
             f'<animate attributeName="opacity" from="0" to="1" begin="0.6s" dur="1.4s" fill="freeze"/></path>')
    b.append(f'<path d="{line}" fill="none" stroke="url(#gl)" stroke-width="3.2" stroke-linecap="round" '
             f'stroke-linejoin="round" pathLength="1000" stroke-dasharray="1000" stroke-dashoffset="1000">'
             f'<animate attributeName="stroke-dashoffset" from="1000" to="0" dur="2.2s" fill="freeze" '
             f'calcMode="spline" keyTimes="0;1" keySplines="0.32 0.72 0 1"/></path>')
    lx, ly = pts[-1]
    b.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="2s" dur=".4s" fill="freeze"/>'
             f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="7" fill="{t["accent2"]}" opacity=".25">'
             f'<animate attributeName="r" values="7;14;7" dur="2.4s" begin="2.4s" repeatCount="indefinite" '
             f'calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .2 1;.4 0 .2 1"/>'
             f'<animate attributeName="opacity" values=".25;0;.25" dur="2.4s" begin="2.4s" repeatCount="indefinite"/></circle>'
             f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="5.5" fill="{t["accent2"]}" stroke="{t["tile"]}" stroke-width="2.5"/></g>')
    # meses
    last_x = -99
    for k, (d, _) in enumerate(weeks):
        prev = weeks[k - 1][0] if k else None
        if prev is not None and d.month != prev.month or k == 0 and d.day <= 7:
            x = x0 + (x1 - x0) * k / max(n - 1, 1)
            if x - last_x > 48 and x < x1 - 20:
                b.append(text(x, 354, MESES[d.month - 1], 14, t["ink3"], 500, "middle"))
                last_x = x
    defs = (f'<linearGradient id="gl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["accent"]}"/>'
            f'<stop offset="1" stop-color="{t["accent2"]}"/></linearGradient>'
            f'<linearGradient id="ga" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["accent"]}" stop-opacity=".22"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient>')
    alt = (f"Atividade no GitHub: {num(total)} contribuições no último ano, {num(ativos)} dias com commit, "
           f"sequência atual de {seq} {'dia' if seq == 1 else 'dias'}.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{alt}">\n<title>{alt}</title>\n<defs>{defs}</defs>\n<g font-family="{FONT}">\n'
            + "\n".join(b) + "\n</g>\n</svg>\n")


if __name__ == "__main__":
    if sys.argv[1] == "--json":
        data = json.load(open(sys.argv[2])); total, days = data["total"], data["days"]; out = sys.argv[3]
    else:
        total, days = fetch(sys.argv[1]); out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    today = date.today()
    for name, t in T.items():
        open(os.path.join(out, f"activity-{name}.svg"), "w").write(card(total, days, t, today))
    print("ok", total)
