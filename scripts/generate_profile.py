#!/usr/bin/env python3
"""
Genera el perfil de GitHub (README.md + assets/*.svg) con datos reales.

Cada bloque es un SVG independiente (para que NO todo sea clicable):
  header, stats, secciones, tarjetas de repositorio (cada una enlaza a su repo
  desde el README), skills con iconos, lenguajes, educacion, actividad, botones.

Variables de entorno:
  GH_TOKEN      token de GitHub (obligatorio salvo MOCK=1)
  PROFILE_USER  usuario (por defecto TrueArchive)
  PROFILE_NAME  fuerza el nombre mostrado (opcional)
  MOCK=1        genera con datos de ejemplo, sin red
"""
import base64, json, os, random, re, textwrap, urllib.request
from datetime import date, datetime, timedelta
from html import escape as e
from pathlib import Path

# ============================================================ CONFIG (editable)
LOGIN = os.environ.get("PROFILE_USER", "TrueArchive")
NAME_OVERRIDE = os.environ.get("PROFILE_NAME", "")
ROLE = "Multiplatform Developer · SysAdmin · Cybersecurity Student"
DEFAULT_BIO = "Building secure software, managing IT infrastructure, and hardening systems."
EMAIL = "contacto0087@gmail.com"
LINKEDIN = ""  # p.ej. "https://www.linkedin.com/in/tu-usuario"  (vacio = no se muestra)
MAX_REPOS = 6  # si no hay repos fijados (pinned) se eligen los mejores automaticamente
SI_VERSION = "13.21.0"  # version de simple-icons usada para los iconos de marca

EDUCATION = [
    ("Cybersecurity in IT Environments", "Specialization Course"),
    ("Multiplatform Application Development (DAM)", "Higher Vocational Education"),
    ("Microcomputer Systems and Networks (SMR)", "Intermediate Vocational Education"),
]


def S(label, slugs=None, color="#8b949e", fb="cpu", tag=None):
    """Herramienta: slugs de simple-icons (se prueban en orden), color de marca,
    icono propio de respaldo si no hay icono de marca, y etiqueta opcional."""
    return dict(label=label, slugs=slugs or [], color=color, fb=fb, tag=tag)


LIGHT = "#c9d1d9"
SKILLS_LEFT = [
    ("Languages", "code", [
        S("Java", ["openjdk", "java"], "#ED8B00"), S("JavaScript", ["javascript"], "#F7DF1E"),
        S("Kotlin", ["kotlin"], "#7F52FF"), S("SQL", [], "#58a6ff", "db"),
        S("Python", ["python"], "#3776AB", tag="basic"), S("C#", ["csharp"], "#9b6bff", tag="basic")]),
    ("Development", "layers", [
        S("React", ["react"], "#61DAFB"), S("Node.js", ["nodedotjs"], "#5FA04E"),
        S("Angular", ["angular"], "#DD0031"), S("Ionic", ["ionic"], "#3880FF"),
        S("Android", ["android"], "#3DDC84"), S("Tailwind CSS", ["tailwindcss"], "#06B6D4")]),
    ("Databases", "db", [
        S("MySQL", ["mysql"], "#4479A1"), S("MariaDB", ["mariadb"], "#7FA8C9"),
        S("PostgreSQL", ["postgresql"], "#4169E1"), S("MongoDB", ["mongodb"], "#47A248"),
        S("SQL Server", ["microsoftsqlserver"], "#CC2927")]),
]
SKILLS_RIGHT = [
    ("Systems & Infrastructure", "server", [
        S("Linux", ["linux"], "#FCC624"), S("Windows Server", ["windows11", "windows"], "#0078D4", "server"),
        S("Active Directory", [], "#0078D4", "key"), S("TCP/IP · VLANs · Firewalls", [], "#3fb950", "network"),
        S("VMware", ["vmware"], "#8FA3AD"), S("Proxmox", ["proxmox"], "#E57000"),
        S("Docker", ["docker"], "#2496ED"), S("Git", ["git"], "#F05032"),
        S("GitHub Actions", ["githubactions"], "#2088FF")]),
    ("Cybersecurity", "shield", [
        S("Vulnerability Analysis", [], "#3fb950", "search"), S("System Hardening", [], "#3fb950", "shield"),
        S("Network Security", [], "#3fb950", "lock"), S("OWASP Top 10", ["owasp"], LIGHT, "alert"),
        S("Applied Cryptography", [], "#3fb950", "key"), S("SIEM & Log Analysis", [], "#3fb950", "eye"),
        S("Incident Response", [], "#3fb950", "alert")]),
]

# ============================================================ tema
W = 840
BG, CARD, BORDER, LINE = "#0d1117", "#161b22", "#30363d", "#21262d"
TXT, MUTED, DIM, GREEN, GREEN2 = "#f0f6fc", "#8b949e", "#484f58", "#2ea043", "#3fb950"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
HEAT = ["#21262d", "#0e4429", "#006d32", "#26a641", "#39d353"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

# ============================================================ iconos propios 16x16 (trazo)
ICONS = {
    "code": '<path d="M5 4 L1.5 8 L5 12 M11 4 L14.5 8 L11 12 M9.5 3 L6.5 13"/>',
    "layers": '<path d="M8 1.5 L14.5 5 L8 8.5 L1.5 5 Z M1.5 8 L8 11.5 L14.5 8 M1.5 11 L8 14.5 L14.5 11"/>',
    "db": '<ellipse cx="8" cy="3.5" rx="5.5" ry="2"/><path d="M2.5 3.5 V12.5 C2.5 13.6 5 14.5 8 14.5 S13.5 13.6 13.5 12.5 V3.5 M2.5 8 C2.5 9.1 5 10 8 10 S13.5 9.1 13.5 8"/>',
    "server": '<rect x="2" y="2" width="12" height="5" rx="1"/><rect x="2" y="9" width="12" height="5" rx="1"/><circle cx="4.7" cy="4.5" r=".6"/><circle cx="4.7" cy="11.5" r=".6"/>',
    "shield": '<path d="M8 1.5 L13.5 3.5 V8 C13.5 11.5 11 13.5 8 14.5 C5 13.5 2.5 11.5 2.5 8 V3.5 Z M5.5 8 L7.2 9.7 L10.5 6.3"/>',
    "mail": '<rect x="1.5" y="3" width="13" height="10" rx="1.5"/><path d="M2 4 L8 9 L14 4"/>',
    "globe": '<circle cx="8" cy="8" r="6.5"/><path d="M1.5 8 H14.5 M8 1.5 C5.5 4 5.5 12 8 14.5 M8 1.5 C10.5 4 10.5 12 8 14.5"/>',
    "network": '<circle cx="8" cy="3" r="1.6"/><circle cx="3" cy="13" r="1.6"/><circle cx="13" cy="13" r="1.6"/><path d="M8 4.6 V8 M8 8 L3 11.4 M8 8 L13 11.4"/>',
    "key": '<circle cx="5" cy="8" r="3"/><path d="M8 8 H14.5 M12 8 V11 M14.5 8 V10.5"/>',
    "search": '<circle cx="7" cy="7" r="4.5"/><path d="M10.5 10.5 L14.5 14.5"/>',
    "lock": '<rect x="3" y="7" width="10" height="7" rx="1.5"/><path d="M5 7 V5 C5 3 11 3 11 5 V7"/>',
    "eye": '<path d="M1 8 C3 4 5.5 3 8 3 S13 4 15 8 C13 12 10.5 13 8 13 S3 12 1 8 Z"/><circle cx="8" cy="8" r="2"/>',
    "alert": '<path d="M8 2 L14.5 13.5 H1.5 Z M8 6.5 V9.5 M8 11.5 V11.6"/>',
    "branch": '<circle cx="4" cy="3.5" r="1.7"/><circle cx="4" cy="12.5" r="1.7"/><circle cx="12" cy="5.5" r="1.7"/><path d="M4 5.2 V10.8 M12 7.2 C12 10 4 9 4 10.8"/>',
    "pin": '<path d="M8 14.5 C8 14.5 3 9.5 3 6.2 A5 5 0 0 1 13 6.2 C13 9.5 8 14.5 8 14.5 Z"/><circle cx="8" cy="6.2" r="1.8"/>',
    "building": '<rect x="3" y="2" width="10" height="12.5" rx="1"/><path d="M6 5 H7 M9 5 H10 M6 8 H7 M9 8 H10 M7 14.5 V11.5 H9 V14.5"/>',
    "star": '<path d="M8 1.8 L9.9 6 L14.3 6.4 L11 9.4 L12 13.8 L8 11.5 L4 13.8 L5 9.4 L1.7 6.4 L6.1 6 Z"/>',
    "fork": '<circle cx="4" cy="3" r="1.6"/><circle cx="12" cy="3" r="1.6"/><circle cx="8" cy="13" r="1.6"/><path d="M4 4.6 V6.5 C4 8 8 7.5 8 9.5 V11.4 M12 4.6 V6.5 C12 8 8 7.5 8 9.5"/>',
    "users": '<circle cx="6" cy="5.5" r="2.5"/><path d="M1.5 13.5 C1.5 10 10.5 10 10.5 13.5 M11 3.2 A2.5 2.5 0 0 1 11 8 M12 10 C13.8 10.3 14.5 11.5 14.5 13.5"/>',
    "cap": '<path d="M8 2.5 L15 6 L8 9.5 L1 6 Z M4 7.8 V11 C4 12.5 12 12.5 12 11 V7.8"/>',
    "cpu": '<rect x="3.5" y="3.5" width="9" height="9" rx="1.5"/><path d="M6 1.5 V3.5 M10 1.5 V3.5 M6 12.5 V14.5 M10 12.5 V14.5 M1.5 6 H3.5 M1.5 10 H3.5 M12.5 6 H14.5 M12.5 10 H14.5"/>',
}


# ============================================================ helpers SVG
def tw(s, size):
    """Anchura aproximada del texto (fuente sans)."""
    return len(s) * size * 0.55


def T(x, y, s, size=12, fill=MUTED, weight="normal", anchor="start", mono=False):
    fam = MONO if mono else SANS
    return (f'<text x="{x:g}" y="{y:g}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{e(str(s))}</text>')


def icon(name, x, y, size=16, color=MUTED):
    s = size / 16
    return (f'<g transform="translate({x:g},{y:g}) scale({s:g})" fill="none" stroke="{color}" '
            f'stroke-width="{1.4 / s:.2f}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def rect(x, y, w, h, fill, stroke=None, rx=8):
    st = f' stroke="{stroke}"' if stroke else ""
    return f'<rect x="{x + .5:g}" y="{y + .5:g}" width="{w - 1:g}" height="{h - 1:g}" rx="{rx}" fill="{fill}"{st}/>'


def svg_doc(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" viewBox="0 0 {w:g} {h:g}" '
            f'role="img" aria-label="{e(label)}">\n<title>{e(label)}</title>\n' + "\n".join(body) + "\n</svg>\n")


def wrap(s, width, max_lines):
    lines = textwrap.wrap(s or "", width=width) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" .,;:")[: width - 1] + "…"
    return lines


def trunc(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


def fmt_date(iso):
    try:
        d = datetime.strptime(iso[:10], "%Y-%m-%d")
        return f"{MONTHS[d.month - 1]} {d.year}"
    except (ValueError, TypeError):
        return ""


# ============================================================ iconos de marca (simple-icons)
_ICON_CACHE = {}


def http_get(url, headers=None, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-svg", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get_content_type()


def si_path(slugs):
    """Devuelve el path 'd' (viewBox 24x24) del primer slug disponible, o None."""
    if os.environ.get("MOCK_NO_NET"):
        return None
    for slug in slugs:
        if slug in _ICON_CACHE:
            if _ICON_CACHE[slug]:
                return _ICON_CACHE[slug]
            continue
        try:
            raw, _ = http_get(f"https://cdn.jsdelivr.net/npm/simple-icons@{SI_VERSION}/icons/{slug}.svg", timeout=10)
            m = re.search(r'<path[^>]*\sd="([^"]+)"', raw.decode("utf-8", "ignore"))
            _ICON_CACHE[slug] = m.group(1) if m else ""
        except Exception:
            _ICON_CACHE[slug] = ""
        if _ICON_CACHE[slug]:
            return _ICON_CACHE[slug]
    return None


def tool_icon(item, x, y, size=16):
    d = si_path(item["slugs"]) if item["slugs"] else None
    if d:
        s = size / 24
        return f'<g transform="translate({x:g},{y:g}) scale({s:.4f})"><path d="{d}" fill="{item["color"]}"/></g>'
    return icon(item["fb"], x, y, size, item["color"])


# ============================================================ datos
REPO_FIELDS = """name description url stargazerCount forkCount isFork isArchived pushedAt
  primaryLanguage{name color}
  languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}"""

QUERY = """query($login:String!){user(login:$login){
  name login bio company location websiteUrl twitterUsername email
  avatarUrl(size:400) createdAt
  followers{totalCount} following{totalCount}
  repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){
    totalCount nodes{""" + REPO_FIELDS + """}}
  pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{""" + REPO_FIELDS + """}}}
  contributionsCollection{
    totalCommitContributions totalIssueContributions
    totalPullRequestContributions totalPullRequestReviewContributions
    contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}
}}"""


def avatar_data_uri(url):
    try:
        raw, mime = http_get(url, timeout=20)
        if not mime.startswith("image/"):
            return ""
        return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"
    except Exception:
        return ""


def norm_repo(r):
    pl = r.get("primaryLanguage") or {}
    return dict(name=r["name"], desc=r.get("description") or "", url=r["url"],
                stars=r["stargazerCount"], forks=r["forkCount"], pushed=r.get("pushedAt") or "",
                lang=pl.get("name", ""), color=pl.get("color") or MUTED)


def fetch():
    token = os.environ["GH_TOKEN"]
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-svg"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload and not payload.get("data"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    u = payload["data"]["user"]
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]

    owned = u["repositories"]["nodes"]
    pinned = [r for r in u["pinnedItems"]["nodes"] if r]
    if pinned:
        shown = pinned[:MAX_REPOS]
    else:
        cand = [r for r in owned if not r["isFork"] and not r["isArchived"]]
        cand.sort(key=lambda r: (r["stargazerCount"], r["pushedAt"] or ""), reverse=True)
        shown = cand[:MAX_REPOS]

    langs = {}
    for r in owned:
        if r["isFork"]:
            continue
        for ed in r["languages"]["edges"]:
            n = ed["node"]
            langs.setdefault(n["name"], [n["color"] or MUTED, 0])[1] += ed["size"]
    langs = sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda t: -t[2])

    return dict(
        name=NAME_OVERRIDE or u["name"] or u["login"], login=u["login"], bio=u["bio"] or "",
        company=(u["company"] or "").lstrip("@"), location=u["location"] or "",
        website=u["websiteUrl"] or "", twitter=u["twitterUsername"] or "",
        avatar=avatar_data_uri(u["avatarUrl"]), since=u["createdAt"][:4],
        repos_total=u["repositories"]["totalCount"], stars=sum(r["stargazerCount"] for r in owned),
        followers=u["followers"]["totalCount"], following=u["following"]["totalCount"],
        total=cal["totalContributions"], commits=cc["totalCommitContributions"],
        prs=cc["totalPullRequestContributions"], issues=cc["totalIssueContributions"],
        reviews=cc["totalPullRequestReviewContributions"],
        days=days, repos=[norm_repo(r) for r in shown], langs=langs)


def mock():
    random.seed(3)
    end = date.today()
    d = end - timedelta(days=364)
    d -= timedelta(days=(d.weekday() + 1) % 7)
    days = []
    while d <= end:
        days.append((d.isoformat(), random.choice([0, 0, 0, 0, 1, 2, 3, 5])))
        d += timedelta(days=1)
    now = end.isoformat()
    return dict(
        name=NAME_OVERRIDE or LOGIN, login=LOGIN, bio="", company="", location="Valencia, Spain",
        website="", twitter="", avatar="", since="2026", repos_total=2, stars=0, followers=0, following=0,
        total=sum(c for _, c in days), commits=140, prs=6, issues=2, reviews=0, days=days,
        repos=[
            dict(name="ScanReport", url="https://github.com/TrueArchive/ScanReport", stars=0, forks=0,
                 pushed=now, lang="Python", color="#3572A5",
                 desc="Escanea redes con Nmap y Nuclei; genera informes PDF explicados en español con IA."),
            dict(name="TrueArchive", url="https://github.com/TrueArchive/TrueArchive", stars=0, forks=0,
                 pushed=now, lang="Python", color="#3572A5",
                 desc="Perfil de GitHub, portafolio técnico y documentación."),
        ],
        langs=[("Python", "#3572A5", 72000), ("Java", "#b07219", 31000), ("JavaScript", "#f1e05a", 18000),
               ("Kotlin", "#A97BFF", 9000), ("HTML", "#e34c26", 4000)])


def streaks(days):
    run = longest = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    seq = days[:-1] if days and days[-1][1] == 0 else days  # hoy puede no tener actividad aun
    cur = 0
    for _, c in reversed(seq):
        if c <= 0:
            break
        cur += 1
    return cur, longest


# ============================================================ bloques SVG
def build_header(D):
    h = 300
    b = [rect(0, 0, W, h, BG, BORDER, 12)]
    b.append(T(40, 56, f"@{D['login']} · on GitHub since {D['since']}", 12, MUTED))
    b.append(T(40, 108, trunc(D["name"], 22), 40, TXT, "bold"))
    b.append(T(40, 142, ROLE, 15, LIGHT))
    for i, ln in enumerate(wrap(D["bio"] or DEFAULT_BIO, 62, 2)):
        b.append(T(40, 172 + i * 20, ln, 13, MUTED))
    # fila de metadatos
    meta = []
    if D["location"]:
        meta.append(("pin", D["location"]))
    if D["company"]:
        meta.append(("building", D["company"]))
    if D["website"]:
        meta.append(("globe", re.sub(r"^https?://|/$", "", D["website"])))
    meta.append(("users", f"{D['followers']} followers · {D['following']} following"))
    x, y = 40, h - 44
    for ic, s in meta:
        s = trunc(s, 30)
        wdt = 22 + tw(s, 12) + 22
        if x + wdt > 600:
            break
        b.append(icon(ic, x, y - 12, 15))
        b.append(T(x + 21, y, s, 12, MUTED))
        x += wdt
    # foto: sola, a la derecha y grande
    r, cx, cy = 90, W - 40 - 90, h / 2
    b.append(f'<defs><clipPath id="avatar"><circle cx="{cx}" cy="{cy:g}" r="{r}"/></clipPath></defs>')
    if D["avatar"]:
        b.append(f'<image href="{D["avatar"]}" x="{cx - r}" y="{cy - r:g}" width="{2 * r}" height="{2 * r}" '
                 f'preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar)"/>')
    else:
        b.append(f'<circle cx="{cx}" cy="{cy:g}" r="{r}" fill="{CARD}"/>')
        b.append(T(cx, cy + 14, D["name"][:2].upper(), 44, GREEN2, "bold", "middle"))
    b.append(f'<circle cx="{cx}" cy="{cy:g}" r="{r}" fill="none" stroke="{BORDER}" stroke-width="2"/>')
    return svg_doc(W, h, b, f"{D['name']} — {ROLE}")


def build_stats(D):
    h = 104
    b = [rect(0, 0, W, h, BG, BORDER, 12)]
    items = [(D["repos_total"], "repositories"), (D["stars"], "stars"), (D["followers"], "followers"),
             (D["total"], "contributions"), (D["commits"], "commits"), (D["prs"], "pull requests")]
    cw = W / len(items)
    for i, (n, lab) in enumerate(items):
        cx = cw * i + cw / 2
        b.append(T(cx, 54, f"{n:,}", 28, TXT, "bold", "middle"))
        b.append(T(cx, 78, lab, 12, MUTED, anchor="middle"))
        if i:
            b.append(f'<line x1="{cw * i:g}" y1="26" x2="{cw * i:g}" y2="78" stroke="{LINE}"/>')
    return svg_doc(W, h, b, "GitHub stats")


def build_section(title):
    h = 44
    b = [rect(0, 0, W, h, BG, None, 12),
         f'<rect x="20" y="13" width="4" height="18" rx="2" fill="{GREEN}"/>',
         T(34, 28, title, 20, TXT, "bold"),
         f'<line x1="{34 + tw(title, 20) + 16:g}" y1="22" x2="{W - 20}" y2="22" stroke="{LINE}"/>']
    return svg_doc(W, h, b, title)


def build_repo_card(r):
    w, h = 410, 150
    b = [rect(0, 0, w, h, CARD, BORDER, 10),
         icon("branch", 20, 18, 16, GREEN2),
         T(44, 31, trunc(r["name"], 28), 16, TXT, "bold"),
         T(w - 20, 31, "↗", 16, MUTED, anchor="end")]
    for i, ln in enumerate(wrap(r["desc"] or "Sin descripción.", 58, 3)):
        b.append(T(20, 62 + i * 18, ln, 12, MUTED))
    fy = h - 20
    b.append(f'<line x1="20" y1="{fy - 22}" x2="{w - 20}" y2="{fy - 22}" stroke="{LINE}"/>')
    x = 20
    if r["lang"]:
        b.append(f'<circle cx="{x + 5}" cy="{fy - 4}" r="5" fill="{r["color"]}"/>')
        b.append(T(x + 16, fy, r["lang"], 12, LIGHT))
        x += 16 + tw(r["lang"], 12) + 18
    for ic, n in (("star", r["stars"]), ("fork", r["forks"])):
        b.append(icon(ic, x, fy - 12, 14))
        b.append(T(x + 19, fy, n, 12, MUTED))
        x += 19 + tw(str(n), 12) + 16
    if r["pushed"]:
        b.append(T(w - 20, fy, f"Updated {fmt_date(r['pushed'])}", 11, DIM, anchor="end"))
    return svg_doc(w, h, b, f"{r['name']} — {r['desc']}")


def chip(item, x, y):
    lab, tag = item["label"], item["tag"]
    w = 9 + 16 + 7 + tw(lab, 12) + 11 + (36 if tag else 0)
    w = round(w)
    b = [rect(x, y, w, 28, BG, BORDER, 7), tool_icon(item, x + 9, y + 6, 16), T(x + 32, y + 18, lab, 12, LIGHT)]
    if tag:
        tx = x + 32 + tw(lab, 12) + 6
        b.append(f'<rect x="{tx:.0f}" y="{y + 7}" width="32" height="14" rx="7" fill="{LINE}"/>')
        b.append(T(round(tx + 16), y + 17, tag, 9, MUTED, anchor="middle"))
    return b, w


def skill_block(x, y0, cw, title, ic, items):
    inner = cw - 32
    rows, cur, cx = [], [], 0
    for it in items:
        wdt = chip(it, 0, 0)[1]
        if cur and cx + wdt > inner:
            rows.append(cur)
            cur, cx = [], 0
        cur.append((it, cx))
        cx += wdt + 8
    rows.append(cur)
    h = 54 + len(rows) * 36 + 8
    b = [rect(x, y0, cw, h, CARD, BORDER, 10), icon(ic, x + 16, y0 + 16, 16, GREEN2),
         T(x + 40, y0 + 29, title, 14, TXT, "bold")]
    for ri, row in enumerate(rows):
        for it, off in row:
            b += chip(it, x + 16 + off, y0 + 50 + ri * 36)[0]
    return b, h


def build_skills():
    cw, gap = 412, 16
    body, ends = [], []
    for col, blocks in enumerate((SKILLS_LEFT, SKILLS_RIGHT)):
        y = 0
        for title, ic, items in blocks:
            b, h = skill_block(col * (cw + gap), y, cw, title, ic, items)
            body += b
            y += h + 16
        ends.append(y - 16)
    return svg_doc(W, max(ends) + 1, body, "Technical expertise")


def build_languages(D):
    langs = D["langs"][:8]
    if not langs:
        return svg_doc(W, 70, [rect(0, 0, W, 70, BG, BORDER, 12),
                               T(20, 40, "No language data yet — it appears once your repos have code.", 12)],
                       "Languages")
    total = sum(l[2] for l in langs) or 1
    h = 70 + ((len(langs) - 1) // 4 + 1) * 28 - 4
    b = [rect(0, 0, W, h, BG, BORDER, 12),
         f'<clipPath id="bar"><rect x="20" y="24" width="800" height="10" rx="5"/></clipPath>']
    x = 20
    segs = []
    for name, color, size in langs:
        sw = 800 * size / total
        segs.append(f'<rect x="{x:.2f}" y="24" width="{sw + .5:.2f}" height="10" fill="{color}"/>')
        x += sw
    b.append('<g clip-path="url(#bar)">' + "".join(segs) + "</g>")
    for i, (name, color, size) in enumerate(langs):
        cx, cy = 20 + (i % 4) * 200, 70 + (i // 4) * 28
        b.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{color}"/>')
        b.append(T(cx + 16, cy, trunc(name, 14), 13, LIGHT, "bold"))
        b.append(T(cx + 16 + tw(trunc(name, 14), 13) * 1.12 + 8, cy, f"{100 * size / total:.1f}%", 12, MUTED))
    return svg_doc(W, h, b, "Most used languages")


def build_education():
    h = 24 + len(EDUCATION) * 48
    b = [rect(0, 0, W, h, BG, BORDER, 12)]
    for i, (t, s) in enumerate(EDUCATION):
        y = 44 + i * 48
        b.append(icon("cap", 20, y - 14, 18, GREEN2))
        b.append(T(50, y, t, 14, TXT, "bold"))
        b.append(T(W - 20, y, s, 12, MUTED, anchor="end"))
        if i < len(EDUCATION) - 1:
            b.append(f'<line x1="20" y1="{y + 20}" x2="{W - 20}" y2="{y + 20}" stroke="{LINE}"/>')
    return svg_doc(W, h, b, "Education")


def build_activity(D):
    days = D["days"]
    h = 262
    b = [rect(0, 0, W, h, BG, BORDER, 12), T(20, 34, "Contribution activity · last 12 months", 12, MUTED)]
    if days:
        first = datetime.strptime(days[0][0], "%Y-%m-%d").date()
        origin = first - timedelta(days=(first.weekday() + 1) % 7)
        cells = []
        for ds, c in days:
            d = datetime.strptime(ds, "%Y-%m-%d").date()
            cells.append(((d - origin).days // 7, (d.weekday() + 1) % 7, c, d))
        ncols = max(c[0] for c in cells) + 1
        step = 800 / ncols
        size = step - 3
        mx = max(c[2] for c in cells) or 1
        last_m, last_x = -1, -99
        for col, row, c, d in cells:
            if c == 0:
                lvl = 0
            elif mx <= 4:
                lvl = min(4, c)
            else:
                lvl = 1 + min(3, int(4 * c / (mx + 1)))
            b.append(f'<rect x="{20 + col * step:.1f}" y="{74 + row * 15}" width="{size:.1f}" height="12" '
                     f'rx="2.5" fill="{HEAT[lvl]}"/>')
            if row == 0 and d.month != last_m and col * step - last_x > 40:
                b.append(T(20 + col * step, 64, MONTHS[d.month - 1], 10, DIM))
                last_m, last_x = d.month, col * step
            elif row == 0:
                last_m = d.month
        # leyenda
        lx = W - 20 - 5 * 15 - 70
        b.append(T(lx, 34, "Less", 10, DIM, anchor="end"))
        for i, col in enumerate(HEAT):
            b.append(f'<rect x="{lx + 6 + i * 15}" y="25" width="12" height="12" rx="2.5" fill="{col}"/>')
        b.append(T(lx + 6 + 5 * 15 + 4, 34, "More", 10, DIM))
    cur, longest = streaks(days)
    best = max((c for _, c in days), default=0)
    b.append(f'<line x1="20" y1="196" x2="{W - 20}" y2="196" stroke="{LINE}"/>')
    items = [(D["total"], "contributions"), (D["commits"], "commits"), (D["prs"], "pull requests"),
             (cur, "day streak"), (longest, "longest streak"), (best, "best day")]
    cw = 800 / len(items)
    for i, (n, lab) in enumerate(items):
        b.append(T(20 + i * cw, 226, f"{n:,}", 20, TXT, "bold"))
        b.append(T(20 + i * cw, 246, lab, 11, MUTED))
    return svg_doc(W, h, b, "Contribution activity")


def build_button(label, ic, slug=None):
    d = si_path([slug]) if slug else None
    w = round(18 + 16 + 10 + tw(label, 13) + 22)
    b = [rect(0, 0, w, 40, CARD, BORDER, 8)]
    if d:
        b.append(f'<g transform="translate(18,12) scale(.6667)"><path d="{d}" fill="{LIGHT}"/></g>')
    else:
        b.append(icon(ic, 18, 12, 16, LIGHT))
    b.append(T(44, 25, label, 13, TXT, "bold"))
    return svg_doc(w, 40, b, label), w


# ============================================================ salida
def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")


def slug_file(name):
    return re.sub(r"[^A-Za-z0-9_.-]", "-", name).lower()


def main():
    D = mock() if os.environ.get("MOCK") else fetch()
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()  # limpia SVG de repos que ya no se muestran

    write("header.svg", build_header(D))
    write("stats.svg", build_stats(D))
    for key, title in (("repositories", "Repositories"), ("expertise", "Technical expertise"),
                       ("languages", "Languages on GitHub"), ("education", "Education"),
                       ("activity", "Activity"), ("connect", "Connect")):
        write(f"section-{key}.svg", build_section(title))
    for r in D["repos"]:
        r["file"] = f"repo-{slug_file(r['name'])}.svg"
        write(r["file"], build_repo_card(r))
    write("skills.svg", build_skills())
    write("languages.svg", build_languages(D))
    write("education.svg", build_education())
    write("activity.svg", build_activity(D))

    buttons = [("Email", "mail", None, f"mailto:{EMAIL}"),
               ("GitHub", "branch", "github", f"https://github.com/{D['login']}")]
    if D["website"]:
        buttons.append(("Website", "globe", None, D["website"]))
    if D["twitter"]:
        buttons.append(("X / Twitter", "globe", "x", f"https://x.com/{D['twitter']}"))
    if LINKEDIN:
        buttons.append(("LinkedIn", "users", None, LINKEDIN))
    btn_html = []
    for label, ic, slug, url in buttons:
        svg, bw = build_button(label, ic, slug)
        fname = f"btn-{slug_file(label)}.svg"
        write(fname, svg)
        btn_html.append(f'<a href="{e(url)}"><img src="./assets/{fname}" height="40" alt="{e(label)}" /></a>')

    def img(f, alt, extra=""):
        return f'<img src="./assets/{f}" width="100%" alt="{e(alt)}" {extra}/>'

    cards = []
    for r in D["repos"]:
        cards.append(f'<a href="{e(r["url"])}"><img src="./assets/{r["file"]}" width="49%" '
                     f'alt="{e(r["name"])}" /></a>')
    repos_html = "\n".join(cards)

    readme = f"""{img('header.svg', D['name'] + ' — ' + ROLE)}
{img('stats.svg', 'GitHub stats')}

{img('section-repositories.svg', 'Repositories')}
{repos_html}

{img('section-expertise.svg', 'Technical expertise')}
{img('skills.svg', 'Technical expertise')}

{img('section-languages.svg', 'Languages on GitHub')}
{img('languages.svg', 'Most used languages')}

{img('section-education.svg', 'Education')}
{img('education.svg', 'Education')}

{img('section-activity.svg', 'Activity')}
{img('activity.svg', 'Contribution activity')}

{img('section-connect.svg', 'Connect')}
{chr(10).join(btn_html)}
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(f"OK: {len(list(OUT.glob('*.svg')))} SVG + README.md ({len(D['repos'])} repos)")


if __name__ == "__main__":
    main()
