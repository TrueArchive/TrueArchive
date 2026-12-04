import base64, json, os, sys, urllib.request
from datetime import date, timedelta
from html import escape as e

LOGIN = os.environ.get("PROFILE_USER", "TrueArchive")
NAME_FALLBACK = os.environ.get("PROFILE_NAME", "")  # optional: overrides the name shown


def fetch():
    """Real data from GitHub GraphQL API (needs GH_TOKEN)."""
    token = os.environ["GH_TOKEN"]
    q = """query($login:String!){user(login:$login){
    avatarUrl(size:160) createdAt followers{totalCount}
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount}}
      contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{contributionCount date}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-svg"})
    with urllib.request.urlopen(req, timeout=30) as r:
        u = json.load(r)["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return {
        "name": NAME_FALLBACK or LOGIN,
        "avatar": fetch_avatar(u["avatarUrl"]),
        "since": u["createdAt"][:4],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
        "followers": u["followers"]["totalCount"],
        "total": cal["totalContributions"],
        "weekly": [sum(w) for w in weeks],
        "days": days,
    }


def fetch_avatar(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "profile-svg"})
        with urllib.request.urlopen(req, timeout=15) as response:
            mime = response.headers.get_content_type()
            if not mime.startswith("image/"):
                return ""
            encoded = base64.b64encode(response.read()).decode("ascii")
        return f"data:{mime};base64,{encoded}"
    except (OSError, ValueError):
        return ""


def streak(days):
    today = date.today().isoformat()
    counts = {d: c for d, c in days}
    cur = date.today()
    if counts.get(today, 0) == 0:
        cur -= timedelta(days=1)  # today may not have activity yet
    n = 0
    while counts.get(cur.isoformat(), 0) > 0:
        n += 1
        cur -= timedelta(days=1)
    return n


if os.environ.get("MOCK"):
    D = {"name": NAME_FALLBACK or LOGIN, "avatar": fetch_avatar("https://github.com/TrueArchive.png?size=160"),
         "since": "2026", "repos": 2, "stars": 0, "followers": 0, "total": 10,
         "weekly": [0] * 44 + [0, 1, 0, 2, 1, 3, 0, 3], "days": []}
else:
    D = fetch()
STREAK = streak(D["days"])

W = 840
L, R = 40, 800
BG, CARD, BORDER = "#0d1117", "#161b22", "#30363d"
TXT, MUTED, DIM, GREEN, GREEN2 = "#f0f6fc", "#8b949e", "#484f58", "#2ea043", "#3fb950"
SANS = '-apple-system, BlinkMacSystemFont, &quot;Segoe UI&quot;, Helvetica, Arial, sans-serif'
MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

out = []
add = out.append


def text(x, y, s, size=12, fill=MUTED, weight="normal", anchor="start", mono=False):
    fam = MONO if mono else SANS
    add(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}">{e(s)}</text>')


def section(y, num, title):
    text(L, y, num, 12, DIM, mono=True)
    text(L + 32, y + 1, title, 18, TXT, "bold")
    add(f'<line x1="{L}" y1="{y+14}" x2="{R}" y2="{y+14}" stroke="#21262d" stroke-width="1"/>')
    return y + 14


# ---------- icons (16x16, stroke only) ----------
ICONS = {
    "code": '<path d="M5 4 L1.5 8 L5 12 M11 4 L14.5 8 L11 12 M9.5 3 L6.5 13"/>',
    "layers": '<path d="M8 1.5 L14.5 5 L8 8.5 L1.5 5 Z M1.5 8 L8 11.5 L14.5 8 M1.5 11 L8 14.5 L14.5 11"/>',
    "db": '<ellipse cx="8" cy="3.5" rx="5.5" ry="2"/>'
          '<path d="M2.5 3.5 V12.5 C2.5 13.6 5 14.5 8 14.5 S13.5 13.6 13.5 12.5 V3.5 '
          'M2.5 8 C2.5 9.1 5 10 8 10 S13.5 9.1 13.5 8"/>',
    "server": '<rect x="2" y="2" width="12" height="5" rx="1"/><rect x="2" y="9" width="12" height="5" rx="1"/>'
              '<circle cx="4.7" cy="4.5" r=".6"/><circle cx="4.7" cy="11.5" r=".6"/>',
    "shield": '<path d="M8 1.5 L13.5 3.5 V8 C13.5 11.5 11 13.5 8 14.5 C5 13.5 2.5 11.5 2.5 8 V3.5 Z '
              'M5.5 8 L7.2 9.7 L10.5 6.3"/>',
}


def icon(name, x, y):
    return (f'<g transform="translate({x},{y})" fill="none" stroke="{MUTED}" stroke-width="1.4" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


# ---------- header ----------
add_header_y = 40
text(L, add_header_y, f"@{LOGIN} · on GitHub since {D['since']}", 12, MUTED)
avatar_cx, avatar_cy = 94, 102
add(f'<defs><clipPath id="avatar-clip"><circle cx="{avatar_cx}" cy="{avatar_cy}" r="36"/></clipPath></defs>')
add(f'<path d="M72 58 H60 V67 M116 58 H128 V68 M52 94 H45 V108 H55 M133 109 H141 V95 H133" '
    f'fill="none" stroke="{GREEN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
for node_x, node_y in ((60, 58), (128, 58), (45, 108), (141, 95)):
    add(f'<circle cx="{node_x}" cy="{node_y}" r="3" fill="{BG}" stroke="{GREEN}" stroke-width="2"/>')
add(f'<circle cx="{avatar_cx}" cy="{avatar_cy}" r="41" fill="{CARD}" stroke="{BORDER}" stroke-width="2"/>')
if D["avatar"]:
    add(f'<image href="{D["avatar"]}" x="58" y="66" width="72" height="72" '
        f'preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar-clip)"/>')
else:
    add(f'<circle cx="{avatar_cx}" cy="{avatar_cy}" r="36" fill="{CARD}"/>')
    text(avatar_cx, avatar_cy + 6, "TA", 20, GREEN, "bold", anchor="middle")
add(f'<circle cx="{avatar_cx}" cy="{avatar_cy}" r="36" fill="none" stroke="{GREEN}" stroke-width="1.5"/>')
text(162, 90, D["name"], 32, TXT, "bold")
text(162, 120, "Multiplatform Developer · SysAdmin · Cybersecurity", 14, "#c9d1d9")
text(162, 144, "Building secure software, managing IT infrastructure, and hardening systems.", 12, MUTED)

# ---------- stats ----------
sy = 172
add(f'<line x1="{L}" y1="{sy}" x2="{R}" y2="{sy}" stroke="#21262d"/>')
stats = [(str(D["repos"]), "repositories"), (str(D["stars"]), "stars"),
         (str(D["followers"]), "followers"), (str(D["total"]), "contributions last year")]
cw = (R - L) / 4
for i, (n, lab) in enumerate(stats):
    x = L + i * cw + (0 if i == 0 else 20)
    text(x, sy + 44, n, 28, TXT, "bold")
    text(x, sy + 66, lab, 12, MUTED)
    if i:
        lx = L + i * cw
        add(f'<line x1="{lx}" y1="{sy+18}" x2="{lx}" y2="{sy+72}" stroke="#21262d"/>')
add(f'<line x1="{L}" y1="{sy+92}" x2="{R}" y2="{sy+92}" stroke="#21262d"/>')

# ---------- 01 selected work ----------
y = section(sy + 140, "01", "Selected work") + 20
cards = [
    ("ScanReport", ["Escanea redes con Nmap y Nuclei;", "genera informes PDF explicados con IA."],
     "Python · Nmap · Nuclei · Groq", "https://github.com/TrueArchive/ScanReport"),
    ("TrueArchive", ["Personal GitHub profile repository,", "technical portfolio, and documentation."],
     "SVG · Markdown · GitHub Actions", "https://github.com/TrueArchive/TrueArchive"),
]
cwid, gap, ch = 372, 16, 120
for i, (t, d, s, url) in enumerate(cards):
    x = L + i * (cwid + gap)
    add(f'<a href="{e(url)}" target="_blank">')
    add(f'<rect x="{x+.5}" y="{y+.5}" width="{cwid-1}" height="{ch-1}" rx="8" fill="{CARD}" stroke="{BORDER}"/>')
    text(x + 20, y + 36, t, 16, TXT, "bold")
    text(x + cwid - 20, y + 36, "↗", 16, MUTED, anchor="end")
    text(x + 20, y + 62, d[0], 12, MUTED)
    text(x + 20, y + 80, d[1], 12, MUTED)
    text(x + 20, y + 104, s, 11, "#6e7681", mono=True)
    add('</a>')
y += ch

# ---------- 02 technical expertise ----------
y = section(y + 56, "02", "Technical expertise") + 20

blocks_left = [
    ("Languages", "code", [("Java", None), ("JavaScript", None), ("Kotlin", None), ("SQL", None),
                           ("Python", "basic"), ("C#", "basic")]),
    ("Development", "layers", [("React", None), ("Node.js", None), ("Angular", None), ("Ionic", None),
                               ("Android", None), ("Tailwind CSS", None)]),
    ("Databases", "db", [("MySQL", None), ("MariaDB", None), ("PostgreSQL", None), ("MongoDB", None),
                         ("SQL Server", None)]),
]
blocks_right = [
    ("Systems & Infrastructure", "server", [("Linux", None), ("Windows Server", None),
                                            ("Active Directory", None), ("TCP/IP · VLANs · Firewalls", None),
                                            ("VMware · Proxmox", None), ("Docker", None), ("Git", None),
                                            ("GitHub Actions", None)]),
    ("Cybersecurity", "shield", [("Vulnerability Analysis", None), ("System Hardening", None),
                                 ("Network Security", None), ("OWASP Top 10", None),
                                 ("Applied Cryptography", None), ("SIEM & Log Analysis", None),
                                 ("Incident Response", None)]),
]


def chip_w(label, tag):
    w = len(label) * 6.3 + 22
    if tag:
        w += 40
    return round(w)


def draw_block(x, y0, title, ic, chips):
    inner = cwid - 32
    rows, cur, cx = [], [], 0
    for c in chips:
        w = chip_w(*c)
        if cur and cx + w > inner:
            rows.append(cur)
            cur, cx = [], 0
        cur.append((c, w, cx))
        cx += w + 8
    rows.append(cur)
    h = 52 + len(rows) * 26 + (len(rows) - 1) * 8 + 16
    add(f'<rect x="{x+.5}" y="{y0+.5}" width="{cwid-1}" height="{h-1}" rx="8" fill="{CARD}" stroke="{BORDER}"/>')
    add(icon(ic, x + 16, y0 + 16))
    text(x + 40, y0 + 29, title, 13, TXT, "bold")
    for ri, row in enumerate(rows):
        ry = y0 + 52 + ri * 34
        for (label, tag), w, off in row:
            cx0 = x + 16 + off
            add(f'<rect x="{cx0+.5}" y="{ry+.5}" width="{w-1}" height="25" rx="6" fill="{BG}" stroke="{BORDER}"/>')
            text(cx0 + 11, ry + 17, label, 12, "#c9d1d9")
            if tag:
                tx = cx0 + 11 + len(label) * 6.3 + 6
                add(f'<rect x="{tx:.0f}" y="{ry+6}" width="32" height="14" rx="7" fill="#21262d"/>')
                text(round(tx + 16), ry + 16, tag, 9, MUTED, anchor="middle")
    return h


def column(x, blocks, y0):
    cy = y0
    for b in blocks:
        cy += draw_block(x, cy, *b) + 16
    return cy - 16


end_l = column(L, blocks_left, y)
end_r = column(L + cwid + gap, blocks_right, y)
y = max(end_l, end_r)

# ---------- 03 education ----------
y = section(y + 56, "03", "Education") + 8
edu = [
    ("Cybersecurity in IT Environments", "Specialization Course"),
    ("Multiplatform Application Development (DAM)", "Higher Vocational Education"),
    ("Microcomputer Systems and Networks (SMR)", "Intermediate Vocational Education"),
]
for i, (t, s) in enumerate(edu):
    ry = y + 30 + i * 44
    add(f'<circle cx="{L+6}" cy="{ry-5}" r="4" fill="#3fb950"/>')
    text(L + 24, ry, t, 14, TXT, "bold")
    text(R, ry, s, 12, MUTED, anchor="end")
    if i < len(edu) - 1:
        add(f'<line x1="{L}" y1="{ry+20}" x2="{R}" y2="{ry+20}" stroke="#21262d"/>')
y = y + 30 + (len(edu) - 1) * 44 + 14

# ---------- 04 contributions ----------
y = section(y + 56, "04", "The year in contributions") + 20
ch = 150
add(f'<rect x="{L+.5}" y="{y+.5}" width="{R-L-1}" height="{ch-1}" rx="8" fill="{CARD}" stroke="{BORDER}"/>')
weeks = D["weekly"]
base = y + 112
x0, avail, bg = L + 19, 722, 4
n = len(weeks)
bw = (avail - (n - 1) * bg) / n
mx = max(weeks) or 1
for i, v in enumerate(weeks):
    h = 3 if v == 0 else 6 + (v / mx) * 60
    fill = "#21262d" if v == 0 else (GREEN if v / mx <= 0.5 else GREEN2)
    add(f'<rect x="{x0 + i*(bw+bg):.1f}" y="{base-h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" fill="{fill}"/>')
text(L + 19, base + 22, "12 months ago", 10, DIM)
text(R - 19, base + 22, "now", 10, DIM, anchor="end")
text(L + 19, y + 30, "Contribution activity", 12, MUTED)
y += ch
text(L, y + 24, f"{D['total']} contributions in the last 12 months · Current streak: {STREAK} day{'' if STREAK == 1 else 's'}", 12, MUTED)
y += 24

# ---------- 05 connect ----------
y = section(y + 56, "05", "Connect") + 34
email = "contacto0087@gmail.com"
add(f'<a href="mailto:{e(email)}">')
text(L, y, email, 14, TXT, "bold")
add('</a>')
add(f'<a href="https://github.com/{e(LOGIN)}">')
text(L + 220, y, "GitHub ↗", 14, TXT, "bold")
add('</a>')

H = y + 48
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
       f'aria-label="TrueArchive GitHub profile">\n<rect width="{W}" height="{H}" fill="{BG}"/>\n'
       + "\n".join(out) + "\n</svg>\n")

out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profile.svg")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(svg)
print("profile.svg written, height", H)
