import os
import datetime
import requests

USER = os.environ.get("USER_NAME", "Kendyzinho")
TOKEN = os.environ.get("ACCESS_TOKEN", "")
HEADERS = {"Authorization": f"bearer {TOKEN}"}
API = "https://api.github.com/graphql"

# ---------- PERFIL (edita esto) ----------
NACIMIENTO = datetime.date(2003, 3, 1)  # 01/03/2003
PERFIL = [
    ("User", "Kendy"),
    ("Role", "Computer Science Student"),
    ("Uptime", None),  # se calcula solo (edad)
    ("Uni", "Universidad de Tarapaca"),
    ("Career", "Ing. Civil en Computacion e Informatica"),
    ("OS", "Linux"),
]
STACK = [
    ("Backend", "Laravel, PHP"),
    ("Frontend", "Angular, JavaScript"),
    ("Database", "MariaDB"),
    ("Other", "Python, Git, Linux"),
]
INTERESES = [
    ("Focus", "Desarrollo web, Bases de datos"),
    ("Also", "Redes, Ingenieria de software"),
]
CONTACTO = [
    ("GitHub", "Kendyzinho"),
    # ("LinkedIn", "tu-usuario"),
    # ("Email", "tu@correo.com"),
]
# -----------------------------------------

ART = r"""
 _  __ _____ _   _ ____  __   __
| |/ /| ____| \ | |  _ \ \ \ / /
| ' / |  _| |  \| | | | | \ V /
| . \ | |___| |\  | |_| |  | |
|_|\_\|_____|_| \_|____/   |_|
""".strip("\n").split("\n")

THEMES = {
    "light_mode": dict(bg="#f6f8fa", text="#24292f", key="#0550ae", val="#0a3069", dots="#b6c2d0"),
    "dark_mode": dict(bg="#0d1117", text="#c9d1d9", key="#58a6ff", val="#a5d6ff", dots="#484f58"),
}

X = 400      # columna de texto
WIDTH = 52   # ancho de cada linea (caracteres)


def gql(query, variables=None):
    r = requests.post(API, json={"query": query, "variables": variables or {}}, headers=HEADERS, timeout=60)
    r.raise_for_status()
    data = r.json()
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def get_stats():
    q = """
    query($login:String!, $cursor:String){
      user(login:$login){
        createdAt
        followers{totalCount}
        repositories(ownerAffiliations:OWNER, first:100, after:$cursor){
          totalCount
          pageInfo{hasNextPage endCursor}
          nodes{stargazerCount}
        }
      }
    }"""
    stars, cursor = 0, None
    while True:
        u = gql(q, {"login": USER, "cursor": cursor})["user"]
        stars += sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
        if not u["repositories"]["pageInfo"]["hasNextPage"]:
            break
        cursor = u["repositories"]["pageInfo"]["endCursor"]

    created = datetime.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    cq = """
    query($login:String!, $from:DateTime!, $to:DateTime!){
      user(login:$login){
        contributionsCollection(from:$from, to:$to){
          totalCommitContributions restrictedContributionsCount
        }
      }
    }"""
    commits = 0
    for year in range(created.year, datetime.date.today().year + 1):
        c = gql(cq, {
            "login": USER,
            "from": f"{year}-01-01T00:00:00Z",
            "to": f"{year}-12-31T23:59:59Z",
        })["user"]["contributionsCollection"]
        commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]

    return dict(
        repos=u["repositories"]["totalCount"],
        stars=stars,
        followers=u["followers"]["totalCount"],
        commits=commits,
    )


def edad():
    hoy = datetime.date.today()
    y = hoy.year - NACIMIENTO.year
    m = hoy.month - NACIMIENTO.month
    if hoy.day < NACIMIENTO.day:
        m -= 1
    if m < 0:
        y -= 1
        m += 12
    return f"{y} anios, {m} meses"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def linea(y, key, val):
    dots = "." * max(2, WIDTH - len(key) - len(str(val)))
    return (
        f'<tspan x="{X}" y="{y}" class="key">{esc(key)}</tspan>:'
        f'<tspan class="dots"> {dots} </tspan>'
        f'<tspan class="val">{esc(val)}</tspan>'
    )


def titulo(y, texto):
    return f'<tspan x="{X}" y="{y}" class="text">- {esc(texto)} {"-" * (WIDTH - len(texto) - 3)}-</tspan>'


def build_svg(t, perfil, stats):
    art = "".join(
        f'<tspan x="30" y="{60 + i * 20}">{esc(l)}</tspan>' for i, l in enumerate(ART)
    )
    y = 40
    out = [f'<tspan x="{X}" y="{y}" class="text">{esc(USER)}@github</tspan>']
    y += 20
    out.append(f'<tspan x="{X}" y="{y}" class="text">{"-" * WIDTH}</tspan>')
    for k, v in perfil:
        y += 20
        out.append(linea(y, k, v))
    for nombre, filas in (("Tech Stack", STACK), ("Intereses", INTERESES), ("Contacto", CONTACTO), ("GitHub Stats", stats)):
        if not filas:
            continue
        y += 30
        out.append(titulo(y, nombre))
        for k, v in filas:
            y += 20
            out.append(linea(y, k, v))
    height = max(y + 30, 240)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="985" height="{height}" font-size="16px">
<style>
text {{ font-family: Consolas, 'Courier New', monospace; fill: {t['text']}; white-space: pre; }}
.key {{ fill: {t['key']}; }}
.val {{ fill: {t['val']}; }}
.dots {{ fill: {t['dots']}; }}
.art {{ fill: {t['key']}; font-size: 15px; }}
</style>
<rect width="985" height="{height}" fill="{t['bg']}" rx="15"/>
<text class="art" xml:space="preserve">{art}</text>
<text xml:space="preserve">{"".join(out)}</text>
</svg>"""


def main():
    s = get_stats()
    perfil = [(k, edad() if v is None else v) for k, v in PERFIL]
    stats = [
        ("Repos", s["repos"]),
        ("Commits", f"{s['commits']:,}"),
        ("Stars", s["stars"]),
        ("Followers", s["followers"]),
    ]
    for name, theme in THEMES.items():
        with open(f"{name}.svg", "w", encoding="utf-8") as f:
            f.write(build_svg(theme, perfil, stats))
    print("SVGs generados:", s)


if __name__ == "__main__":
    main()
