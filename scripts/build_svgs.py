#!/usr/bin/env python3
"""
Genera las 4 tarjetas SVG del perfil (neofetch, projects, languages, activity).

- Sin token: usa DATA (solo datos verificados públicamente; lo demás se muestra como "—").
- Con GITHUB_TOKEN: consulta la API GraphQL de GitHub y rellena todo con datos reales.

Uso:  python3 scripts/build_svgs.py
      GITHUB_TOKEN=xxx python3 scripts/build_svgs.py
"""
import json, os, random, sys, urllib.request
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

# ───────────────────────── DATOS (editables) ─────────────────────────
# None  => dato no visible públicamente => se pinta "—"  (EDITAR o dejar que lo rellene la API)
DATA = {
    "login": "TrueArchive",
    "created": "2026-11-10",                      # "Joined" del perfil
    "role": "Full-Stack Developer & Cybersecurity",
    "about": ["Desarrollador full-stack enfocado en ciberseguridad ·",
              "herramientas de análisis y seguridad · ScanReport"],
    "website": None,                              # EDITAR: no aparece en tu bio pública
    "repos": 2,                                   # pestaña Repositories
    "stars": 0,                                   # ScanReport: 0 estrellas
    "followers": None,                            # EDITAR
    "following": None,                            # EDITAR
    "contributions": None,                        # EDITAR
    "active_days": None,                          # EDITAR
    "streak": None,                               # EDITAR
    "longest": None,                              # EDITAR
    "commits_year": "9+",                         # ScanReport tiene 9 commits (cuenta creada en 2026)
    "grid": None,                                 # columnas de 7 recuentos diarios (26 semanas); None = vacío
    "languages": [("Python", 100.0, "#3776ab")],  # único lenguaje visible en ScanReport; EDITAR %
    "projects": [{
        "name": "ScanReport", "stars": 0, "lang": "Python", "color": "#3776ab",
        "desc": ["Escanea una red con Nmap y Nuclei y genera un informe",
                 "PDF explicado en español con IA (Groq)"],
    }],
}
TODAY = date.fromisoformat(os.environ["TODAY"]) if os.environ.get("TODAY") else date.today()


# ───────────────────────── API opcional ─────────────────────────
def fetch_api(login, token):
    q = """query($login:String!){user(login:$login){
      createdAt followers{totalCount} following{totalCount}
      repositories(privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false, first:50,
                   orderBy:{field:STARGAZERS,direction:DESC}){
        totalCount
        nodes{name description stargazerCount
              languages(first:8, orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{totalCommitContributions
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-svg-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]


def wrap(text, width, maxlines=2):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) > maxlines:
        lines = lines[:maxlines]
        lines[-1] = lines[-1][:width - 1] + "…"
    return lines


def apply_api(d, u):
    d["created"] = u["createdAt"][:10]
    d["followers"] = u["followers"]["totalCount"]
    d["following"] = u["following"]["totalCount"]
    repos = u["repositories"]["nodes"]
    d["repos"] = u["repositories"]["totalCount"]
    d["stars"] = sum(r["stargazerCount"] for r in repos)
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    d["contributions"] = cal["totalContributions"]
    d["commits_year"] = cc["totalCommitContributions"]
    days = [x for w in cal["weeks"] for x in w["contributionDays"]]
    counts = [x["contributionCount"] for x in days]
    d["active_days"] = sum(1 for c in counts if c > 0)
    longest = cur = 0
    for c in counts:
        cur = cur + 1 if c > 0 else 0
        longest = max(longest, cur)
    streak, i = 0, len(counts) - 1
    if counts and counts[i] == 0:
        i -= 1                      # hoy aún sin actividad no corta la racha
    while i >= 0 and counts[i] > 0:
        streak += 1
        i -= 1
    d["streak"], d["longest"] = streak, longest
    d["grid"] = [[x["contributionCount"] for x in w["contributionDays"]] for w in cal["weeks"][-26:]]
    agg, col = {}, {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            agg[n] = agg.get(n, 0) + e["size"]
            col[n] = e["node"]["color"] or "#8b949e"
    tot = sum(agg.values())
    if tot:
        d["languages"] = [(n, s * 100 / tot, col[n]) for n, s in sorted(agg.items(), key=lambda x: -x[1])[:5]]
    known = {p["name"]: p for p in DATA["projects"]}
    projs = []
    for r in repos:
        if r["name"].lower() == d["login"].lower():
            continue                # excluye el repo de perfil
        langs = r["languages"]["edges"]
        lang = langs[0]["node"]["name"] if langs else ""
        color = (langs[0]["node"]["color"] if langs else None) or "#8b949e"
        lines = wrap(r["description"], 52) if r["description"] else known.get(r["name"], {}).get("desc", ["Sin descripción"])
        projs.append({"name": r["name"], "stars": r["stargazerCount"], "lang": lang, "color": color, "desc": lines})
    if projs:
        d["projects"] = projs[:6]


# ───────────────────────── estilo ─────────────────────────
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono','DejaVu Sans Mono',monospace"
C = dict(bg="#0d1117", bar="#161b22", line="#21262d", border="#30363d", borderblue="#1f4f8b",
         blue="#58a6ff", white="#e6edf3", text="#c9d1d9", dim="#6e7681", green="#3fb950",
         cyan="#56b6c2", track="#30363d")
W = 900
CW = 0.6  # ancho de carácter monospace / font-size (estimación)


def fmt(v):
    if v is None:
        return "—"
    return f"{v:,}" if isinstance(v, int) else str(v)


def uptime(created, today):
    c = date.fromisoformat(created)
    days = (today - c).days
    if days < 31:
        return f"{days} days"
    months = (today.year - c.year) * 12 + today.month - c.month - (1 if today.day < c.day else 0)
    y, m = divmod(months, 12)
    parts = []
    if y:
        parts.append(f"{y} year{'s' if y != 1 else ''}")
    if m:
        parts.append(f"{m} month{'s' if m != 1 else ''}")
    return ", ".join(parts)


def svg_open(h, label, border=None):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'role="img" aria-label="{escape(label)}">'
            f'<rect x="1" y="1" width="{W-2}" height="{h-2}" rx="12" fill="{C["bg"]}" stroke="{border or C["border"]}" stroke-width="1.5"/>'
            f'<path d="M1.75 42 V13 A11.25 11.25 0 0 1 13 1.75 H{W-13} A11.25 11.25 0 0 1 {W-1.75} 13 V42 Z" fill="{C["bar"]}"/>'
            f'<line x1="1.75" y1="42" x2="{W-1.75}" y2="42" stroke="{C["line"]}"/>'
            f'<circle cx="28" cy="22" r="6.5" fill="#ff5f57"/><circle cx="50" cy="22" r="6.5" fill="#febc2e"/>'
            f'<circle cx="72" cy="22" r="6.5" fill="#28c840"/>'
            f'<g font-family="{FONT}">')


def t(x, y, s, fill, size=14, weight="normal", anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" xml:space="preserve" {extra}>{escape(str(s))}</text>')


def dots(x1, x2, y):
    if x2 - x1 < 12:
        return ""
    return (f'<line x1="{x1:.1f}" y1="{y-4}" x2="{x2:.1f}" y2="{y-4}" stroke="{C["dim"]}" stroke-width="2" '
            f'stroke-dasharray="0.1 6" stroke-linecap="round"/>')


def rule(x1, x2, y):
    return f'<line x1="{x1:.1f}" y1="{y-5}" x2="{x2:.1f}" y2="{y-5}" stroke="{C["border"]}" stroke-width="1.5"/>'


def badge(x, y, lang, color, size=24):
    ab = {"Python": "Py", "TypeScript": "TS", "JavaScript": "JS", "Rust": "Rs", "HTML": "<>",
          "Go": "Go", "Shell": "$_", "C": "C", "C++": "C+"}.get(lang, (lang[:2] or "··"))
    dark = color.lower() in ("#f1e05a", "#dea584")
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="6" fill="{color}"/>'
            + t(x + size / 2, y + size / 2 + 4.5, ab, "#0d1117" if dark else "#fff", 12, "bold", "middle"))


# ───────────────────────── 1) neofetch ─────────────────────────
ART = [
    r'          _.--"""""--._',
    r"        .'   .------.   '.",
    r"       /    /  ____  \    \ ",
    r"      |    |  /    \  |    |",
    r"      |    |  |    |  |    |",
    '    .-\'"""""\'"""""""""""\'"""-.',
    r"    |  ::::::::::::::::::::  |",
    r"    |  ::::::::::::::::::::  |",
    r"    |  :::::::::  :::::::::  |",
    r"    |  :::::::: () ::::::::  |",
    r"    |  :::::::::  :::::::::  |",
    r"    |  :::::::::||:::::::::  |",
    r"    |  ::::::::::::::::::::  |",
    r"    '-.____________________.-'",
]


def neofetch(d):
    login = d["login"]
    h = 636
    s = [svg_open(h, f"{login}@github neofetch", C["borderblue"])]
    pw = (len(login) + 7) * 15 * CW
    s.append(t(32, 84, f"{login}@github", C["blue"], 15, "bold") +
             t(32 + pw, 84, ":~$", C["white"], 15, "bold") +
             t(32 + pw + 36, 84, "neofetch", C["white"], 15))
    ax, ay, lh = 36, 214, 17
    for i, line in enumerate(ART):
        s.append(t(ax, ay + i * lh, line, C["cyan"], 13.5, extra='opacity="0.9"'))
    rnd = random.Random(7)
    for _ in range(26):
        s.append(t(rnd.randint(30, 330), rnd.randint(130, 585), rnd.choice(".:'`,"), C["cyan"], 13,
                   extra=f'opacity="{rnd.choice([0.25, 0.4, 0.55])}"'))
    x0, x1 = 372, W - 32
    fs, cw, lh2, y = 14.5, 14.5 * CW, 25, 130

    def title(txt, y, first=False):
        tw = len(txt) * 15 * CW
        lead = "" if first else t(x0, y, "—", C["dim"], 15)
        tx = x0 if first else x0 + 22
        return lead + t(tx, y, txt, C["blue"], 15, "bold") + rule(tx + tw + 10, x1, y)

    def kv(label, val, y):
        lx = x0 + 18
        lab = t(x0, y, ".", C["dim"], fs) + t(lx, y, label + ":", C["blue"], fs)
        vs = x1 - len(str(val)) * cw
        return lab + dots(lx + (len(label) + 1) * cw + 8, vs - 8, y) + t(x1, y, val, C["white"], fs, anchor="end")

    xm = x0 + 232

    def pair(l1, v1, l2, v2, y):
        a = t(x0, y, ".", C["dim"], fs) + t(x0 + 18, y, l1 + ":", C["blue"], fs)
        a += dots(x0 + 18 + (len(l1) + 1) * cw + 8, xm - len(str(v1)) * cw - 8, y) + t(xm, y, v1, C["white"], fs, anchor="end")
        rx = xm + 34
        b = t(xm + 14, y, "|", C["dim"], fs) + t(rx, y, l2 + ":", C["blue"], fs)
        b += dots(rx + (len(l2) + 1) * cw + 8, x1 - len(str(v2)) * cw - 8, y) + t(x1, y, v2, C["white"], fs, anchor="end")
        return a + b

    s.append(title(f"{login}@github", y, True)); y += lh2
    s.append(kv("Name", login, y)); y += lh2
    s.append(kv("Role", d["role"], y)); y += lh2
    s.append(kv("Uptime", uptime(d["created"], TODAY), y)); y += lh2
    langs = ", ".join(n for n, _, _ in d["languages"]) or "—"
    s.append(kv("Languages", langs, y)); y += lh2 * 2
    s.append(title("About", y)); y += lh2
    for ln in d["about"]:
        s.append(t(x0 + 22, y, ln, C["white"], fs)); y += lh2 - 1
    y += lh2 - 8
    s.append(title("Contact", y)); y += lh2
    s.append(kv("GitHub", f"github.com/{login}", y)); y += lh2
    if d.get("website"):
        s.append(kv("Website", d["website"], y)); y += lh2
    y += lh2 - 8
    s.append(title("GitHub Stats", y)); y += lh2
    s.append(pair("Repos", fmt(d["repos"]), "Stars", fmt(d["stars"]), y)); y += lh2
    s.append(pair("Followers", fmt(d["followers"]), "Following", fmt(d["following"]), y)); y += lh2
    s.append(pair("Contributions", fmt(d["contributions"]), "Active days", fmt(d["active_days"]), y)); y += lh2
    st = f"{d['streak']}d" if d["streak"] is not None else "—"
    lg = f"{d['longest']}d" if d["longest"] is not None else "—"
    s.append(pair("Streak", st, "Best streak", lg, y)); y += lh2
    s.append(t(32, h - 30, f"{login}@github", C["blue"], 15, "bold") + t(32 + pw, h - 30, ":~$", C["white"], 15, "bold"))
    s.append("</g></svg>")
    return "".join(s)


# ───────────────────────── 2) projects ─────────────────────────
def projects(d):
    ps = d["projects"]
    rowh = 66
    h = 126 + rowh * len(ps) + 22
    s = [svg_open(h, "ls ~/projects")]
    s.append(t(32, 84, "$", C["green"], 15, "bold") + t(54, 84, "ls ~/projects", C["white"], 15, "bold"))
    y = 116
    for p in ps:
        s.append(f'<line x1="24" y1="{y}" x2="{W-24}" y2="{y}" stroke="{C["line"]}"/>')
        cy = y + rowh / 2
        s.append(t(36, cy + 5, "drwx", C["green"], 14))
        s.append(badge(110, cy - 12, p["lang"], p["color"]))
        s.append(t(148, cy + 5, p["name"] + "/", C["blue"], 15, "bold"))
        nx = max(148 + (len(p["name"]) + 2) * 15 * CW + 28, 300)
        if len(p["desc"]) == 1:
            s.append(t(nx, cy + 5, p["desc"][0], C["text"], 13.5))
        else:
            s.append(t(nx, cy - 3, p["desc"][0], C["text"], 13.5))
            s.append(t(nx, cy + 15, p["desc"][1], C["text"], 13.5))
        s.append(t(W - 36, cy + 5, f"* {fmt(p['stars'])}", C["green"], 14, anchor="end"))
        y += rowh
    s.append(f'<line x1="24" y1="{y}" x2="{W-24}" y2="{y}" stroke="{C["line"]}"/>')
    s.append("</g></svg>")
    return "".join(s)


# ───────────────────────── 3) languages ─────────────────────────
def languages(d):
    ls = d["languages"]
    rowh = 46
    h = 112 + rowh * len(ls) + 50
    s = [svg_open(h, "cat languages.txt")]
    s.append(t(32, 84, "$", C["green"], 15, "bold") + t(54, 84, "cat languages.txt", C["white"], 15, "bold"))
    y = 128
    tx0, tx1 = 250, 790
    for n, pct, col in ls:
        s.append(badge(36, y - 8, n, col))
        s.append(t(76, y + 9, n, C["white"], 15, "bold"))
        s.append(f'<rect x="{tx0}" y="{y}" width="{tx1-tx0}" height="14" rx="7" fill="{C["track"]}"/>')
        fw = max(14, (tx1 - tx0) * pct / 100)
        s.append(f'<rect x="{tx0}" y="{y}" width="{fw:.1f}" height="14" rx="7" fill="{col}"/>')
        label = "<1%" if pct < 1 else f"{round(pct)}%"
        s.append(t(W - 36, y + 12, label, C["text"], 14, anchor="end"))
        y += rowh
    s.append(t(36, h - 24, "# calculado sobre los repositorios públicos analizados", C["dim"], 12.5))
    s.append("</g></svg>")
    return "".join(s)


# ───────────────────────── 4) activity ─────────────────────────
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]


def activity(d):
    h = 336
    s = [svg_open(h, "git log --since=26.weeks")]
    s.append(t(32, 84, "$", C["green"], 15, "bold") + t(54, 84, "git log --since=26.weeks", C["white"], 15, "bold"))
    grid = d["grid"] or [[0] * 7 for _ in range(26)]
    mx = max([max(c) for c in grid if c] + [0])

    def lvl(c):
        if c <= 0 or mx == 0:
            return 0
        return 4 if mx == 1 else min(4, 1 + int(3 * (c - 1) / (mx - 1) + 0.5))

    gx, gy, cell, pitch = 36, 124, 18, 22
    for ci, week in enumerate(grid):
        for ri, c in enumerate(week):
            s.append(f'<rect x="{gx + ci*pitch}" y="{gy + ri*pitch}" width="{cell}" height="{cell}" rx="3" fill="{LEVELS[lvl(c)]}"/>')
    mx_ = 680

    def metric(y, label, val):
        return (t(mx_, y, label, C["dim"], 12.5, extra='letter-spacing="1.5"') +
                t(mx_, y + 34, val, C["white"], 27, "bold",
                  extra='font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif"'))

    st = f"{d['streak']} day{'s' if d['streak'] != 1 else ''}" if d["streak"] is not None else "—"
    lg = f"{d['longest']} days" if d["longest"] is not None else "—"
    s.append(metric(136, "STREAK", st))
    s.append(metric(206, "LONGEST", lg))
    s.append(metric(276, "COMMITS THIS YEAR", fmt(d["commits_year"])))
    s.append("</g></svg>")
    return "".join(s)


def main():
    d = json.loads(json.dumps(DATA))
    d["languages"] = [tuple(x) for x in d["languages"]]
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        try:
            apply_api(d, fetch_api(d["login"], tok))
            print("OK: datos reales obtenidos de la API de GitHub")
        except Exception as e:  # no romper el perfil si falla la API
            print("AVISO: API no disponible, uso DATA estático:", e, file=sys.stderr)
    OUT.mkdir(exist_ok=True)
    for name, fn in [("neofetch", neofetch), ("projects", projects), ("languages", languages), ("activity", activity)]:
        (OUT / f"{name}.svg").write_text(fn(d), encoding="utf-8")
        print("escrito", OUT / f"{name}.svg")


if __name__ == "__main__":
    main()
