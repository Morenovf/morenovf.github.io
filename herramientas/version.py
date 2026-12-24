#!/usr/bin/env python3
"""Control de versiones de la web.

  python3 herramientas/version.py nueva pagina.html "Título" "Cambio 1" "Cambio 2"
      Los textos pueden llevar traducción: "español|English|italiano".
      Guarda la portada actual en /vN/ y publica pagina.html como versión N+1.
  python3 herramientas/version.py restaurar N
      Vuelve a poner la versión N en portada (como una versión nueva, sin borrar nada).
  python3 herramientas/version.py idiomas
      Regenera /en/, /it/, /blog/ y /versiones/ tras editar index.html o blog.json a mano.
"""
import datetime, html, json, math, pathlib, re, shutil, sys

R = pathlib.Path(__file__).resolve().parent.parent
DB, HOME = R / "versiones.json", R / "index.html"
SITE = "https://morenovf.github.io/"
NOINDEX = '<meta name="robots" content="noindex">\n'
DESC = {
    "en": "Morenovf. Sound and technology for live events. Networked audio, systems and cloud.",
    "it": "Morenovf. Suono e tecnologia per eventi dal vivo. Audio in rete, sistemi e cloud.",
}
OG = {"en": "Sound and technology for live events", "it": "Suono e tecnologia per eventi dal vivo"}


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


MESES = {
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
    "en": "January February March April May June July August September October November December".split(),
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(),
}
BLOG = {
    "es": ("Volver a la web", "Todas las entradas", "Notas sobre sonido, redes y eventos.", "Idioma"),
    "en": ("Back to the website", "All posts", "Notes on sound, networks and events.", "Language"),
    "it": ("Torna al sito", "Tutti gli articoli", "Appunti su suono, reti ed eventi.", "Lingua"),
}
CSS_BLOG = """:root{color-scheme:dark}*{box-sizing:border-box;min-width:0}
body{margin:0;background:#07070c;color:#f4f1f7;font:300 19px/1.65 Outfit,system-ui,sans-serif}
main{max-width:720px;margin:auto;padding:clamp(28px,6vw,72px) 20px 96px}a{color:#7cc8ee;text-underline-offset:.18em}
.top{display:flex;justify-content:space-between;align-items:center;gap:16px;font-size:17px}.top>a{color:inherit}
nav{display:flex;border:1px solid #2b2b3a;border-radius:12px;padding:4px}nav a{width:44px;line-height:44px;text-align:center;border-radius:9px;text-decoration:none;color:#b9b5c6;font-size:15px}nav [aria-current]{background:#272736;color:#f4f1f7}
h1{font-weight:200;font-size:clamp(42px,9vw,84px);line-height:1.02;letter-spacing:-.04em;margin:52px 0 14px;text-wrap:balance}
time{display:block;color:#b9b5c6;font-size:17px}svg{display:block;width:100%;height:72px;margin:38px 0 34px}
h2{font-weight:400;font-size:27px;line-height:1.25;letter-spacing:-.015em;margin:44px 0 10px}p{margin:0 0 20px;max-width:64ch}ul{margin:0 0 20px;padding-left:22px}li{margin:8px 0}li::marker{color:#ff8a66}b{font-weight:500}
figure{margin:34px 0}figure img{display:block;width:100%;height:auto;border-radius:12px;background:#12121b}figure img[height="738"]{max-width:360px}figcaption{font-size:15px;line-height:1.5;color:#b9b5c6;margin-top:10px}
.list{list-style:none;padding:0;margin:44px 0 0}.list li{margin:0;border-top:1px solid #2b2b3a}.list a{display:block;padding:26px 0;color:inherit;text-decoration:none}.list strong{display:block;font-weight:400;font-size:28px;line-height:1.2;margin:4px 0 8px}.list a:hover strong{text-decoration:underline}.list span{color:#b9b5c6}
:focus-visible{outline:2px solid #7cc8ee;outline-offset:3px}"""


def fecha(iso, l):
    d = datetime.date.fromisoformat(iso)
    return f"{MESES['en'][d.month - 1]} {d.day}, {d.year}" if l == "en" else f"{d.day} {'de ' if l == 'es' else ''}{MESES[l][d.month - 1]} {'de ' if l == 'es' else ''}{d.year}"


def onda():
    """Franja de espectro, dibujada con código."""
    c = [(255, 138, 102), (236, 127, 192), (178, 160, 240), (124, 200, 238), (240, 220, 192)]
    out = ""
    for i in range(90):
        t = i / 89 * 3.999
        k, f = int(t), t - int(t)
        rgb = ",".join(str(round(a + (b - a) * f)) for a, b in zip(c[k], c[k + 1]))
        h = 8 + 52 * abs(math.sin(i * .37) * math.cos(i * .11)) + 12 * abs(math.sin(i * 1.9))
        out += f'<rect x="{i * 8}" y="{72 - h:.0f}" width="4.6" height="{h:.0f}" rx="2" fill="rgb({rgb})"/>'
    return f'<svg viewBox="0 0 720 72" preserveAspectRatio="none" aria-hidden="true">{out}</svg>'


def bloque(t):
    """Texto sencillo: '## título', listas con '- ', **negrita**, [enlaces](url) y fotos ![alt](/ruta.jpg ANCHOxALTO) con el pie en la línea siguiente."""
    enl = lambda x: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"\[([^]]+)\]\(((?:https://|/)[^)\s]*)\)", r'<a href="\2">\1</a>', html.escape(x)))
    if t.startswith("## "):
        return f"<h2>{enl(t[3:])}</h2>"
    if t.startswith("!["):
        alt, src, w, h, pie = re.match(r"!\[([^]]*)\]\((/\S+) (\d+)x(\d+)\)\n(.*)", t).groups()
        return f'<figure><img src="{src}" alt="{html.escape(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async"><figcaption>{enl(pie)}</figcaption></figure>'
    if t.startswith("- "):
        return "<ul>" + "".join(f"<li>{enl(x[2:])}</li>" for x in t.split("\n")) + "</ul>"
    return f"<p>{enl(t)}</p>"


def blog():
    """Crea /blog/ en los tres idiomas y pone las tres últimas entradas en la portada."""
    f = R / "blog.json"
    s = HOME.read_text(encoding="utf-8")
    if not f.exists() or "<!--B-->" not in s:
        return
    e = html.escape
    posts = sorted(json.loads(f.read_text(encoding="utf-8")), key=lambda p: p["fecha"], reverse=True)
    pre = {"es": "", "en": "/en", "it": "/it"}
    for l in LANGS:
        volver, todas, intro, idioma = BLOG[l]

        def pagina(ruta, titulo, desc, cuerpo, atras, foto=""):
            nav = "".join(f'<a href="{pre[k]}{ruta}" lang="{k}" data-l="{n}"{" aria-current=page" if k == l else ""}>{k.upper()}</a>' for n, k in enumerate(LANGS))
            alt = "".join(f'<link rel="alternate" hreflang="{k}" href="{SITE[:-1]}{pre[k]}{ruta}">\n' for k in LANGS)
            put(R / (pre[l] + ruta).strip("/") / "index.html", f"""<!DOCTYPE html>
<html lang="{l}"><head><meta charset="utf-8"><title>{e(titulo)} · Morenovf</title>
<meta name="description" content="{e(desc)}"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}">{foto and f'<meta property="og:image" content="{SITE[:-1]}{foto}">'}
<link rel="canonical" href="{SITE[:-1]}{pre[l]}{ruta}">
{alt}<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@200;300;400;500&display=swap">
<style>{CSS_BLOG}</style></head><body><script src="/fondo.js" data-hueco="720"></script><main>
<div class="top"><a href="{atras[0]}">{atras[1]}</a><nav aria-label="{idioma}">{nav}</nav></div>
{cuerpo}
</main>
<script>document.querySelectorAll("nav a").forEach(a=>a.onclick=()=>{{try{{localStorage.setItem("fm-l",a.dataset.l)}}catch{{}}}})</script>
</body></html>
""")

        filas = "".join(f'<li><a href="{pre[l]}/blog/{p["slug"]}/"><time datetime="{p["fecha"]}">{fecha(p["fecha"], l)}</time><strong>{e(tr(p["titulo"], l))}</strong><span>{e(tr(p["resumen"], l))}</span></a></li>' for p in posts)
        pagina("/blog/", "Blog", intro, f'<h1>Blog</h1>\n<p>{intro}</p>\n<ul class="list">{filas}</ul>', (pre[l] + "/", volver))
        for p in posts:
            t = tr(p["titulo"], l)
            pagina(f'/blog/{p["slug"]}/', t, tr(p["resumen"], l), f'<article><h1>{e(t)}</h1>\n<time datetime="{p["fecha"]}">{fecha(p["fecha"], l)}</time>\n{onda()}\n' + "\n".join(bloque(x) for x in tr(p["texto"], l)) + "</article>", (pre[l] + "/blog/", todas), p.get("foto", ""))
    t3 = lambda v: f'data-t="{e(tr(v, "en"))}|{e(tr(v, "it"))}">{e(tr(v, "es"))}'
    items = "".join(f'<li><a href="/blog/{p["slug"]}/" data-h="/blog/{p["slug"]}/"><small {t3({k: fecha(p["fecha"], k) for k in LANGS})}</small><b {t3(p["titulo"])}</b><span {t3(p["resumen"])}</span></a></li>' for p in posts[:3])
    HOME.write_text(re.sub(r"<!--B-->.*?<!--/B-->", lambda m: f"<!--B-->{items}<!--/B-->", s, flags=re.S), encoding="utf-8")


def idiomas():
    blog()
    s = HOME.read_text(encoding="utf-8")
    for l in ("en", "it"):
        t = s.replace('<html lang="es">', f'<html lang="{l}">', 1)
        t = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + DESC[l], t, count=1)
        t = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m[1] + OG[l], t, count=1)
        for tag in ('<link rel="canonical" href="', '<meta property="og:url" content="'):
            t = t.replace(f'{tag}{SITE}"', f'{tag}{SITE}{l}/"', 1)
        put(R / l / "index.html", t)


UI = {
    "es": ("Versiones de la web", "Volver a la web", "Cada versión publicada se conserva para poder consultarla. Abre cualquiera para verla.", "Publicada ahora", "Idioma"),
    "en": ("Website versions", "Back to the website", "Every published version is kept for reference. Open any of them to see it.", "Live now", "Language"),
    "it": ("Versioni del sito", "Torna al sito", "Ogni versione pubblicata viene conservata per poterla consultare. Aprine una per vederla.", "Online ora", "Lingua"),
}
LANGS = list(UI)


def tr(v, l):
    """Texto en el idioma l. Si falta la traducción, usa el español."""
    return v if isinstance(v, str) else v.get(l) or v["es"]


def multi(texto):
    """'es|en|it' -> textos por idioma."""
    partes = [x.strip() for x in texto.split("|")]
    return dict(zip(LANGS, partes)) if len(partes) > 1 else texto


def historial(db):
    # Con una sola versión no hay historial que enseñar: ni páginas ni enlace en el pie
    solo = len(db) < 2
    for f in (HOME, R / "en" / "index.html", R / "it" / "index.html"):
        f.write_text(re.sub(r'<span id="hist"(?: hidden)?>', f'<span id="hist"{" hidden" if solo else ""}>', f.read_text(encoding="utf-8")), encoding="utf-8")
    for d in (R / "versiones", R / "en" / "versiones", R / "it" / "versiones"):
        shutil.rmtree(d, ignore_errors=True)
    if solo:
        return
    e = html.escape
    base = {"es": "/", "en": "/en/", "it": "/it/"}
    for l in LANGS:
        h1, volver, intro, ahora, idioma = UI[l]
        rows = "".join(
            f'<li><a href="{base[l] if i == 0 else "/v%d/" % v["n"]}"><b>{v["n"]}</b><span><strong>{e(tr(v["titulo"], l))}</strong>'
            f'<small>{ahora + " · " if i == 0 else ""}{e(v["fecha"])}</small></span></a>'
            f'<ul>{"".join(f"<li>{e(tr(c, l))}</li>" for c in v["cambios"])}</ul></li>'
            for i, v in enumerate(db))
        nav = "".join(
            f'<a href="{base[k]}versiones/" lang="{k}" data-l="{n}"{" aria-current=page" if k == l else ""}>{k.upper()}</a>'
            for n, k in enumerate(LANGS))
        carpeta = R / "versiones" if l == "es" else R / l / "versiones"
        carpeta.mkdir(parents=True, exist_ok=True)
        put(carpeta / "index.html", f"""<!DOCTYPE html>
<html lang="{l}"><head><meta charset="utf-8"><title>{h1}</title>
{NOINDEX}<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@200;300;400;500&display=swap">
<style>
:root{{color-scheme:dark}}*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:#07070c;color:#f4f1f7;font:300 17px/1.55 Outfit,system-ui,sans-serif}}
main{{max-width:900px;margin:auto;padding:clamp(32px,7vw,88px) 20px}}
h1{{font-weight:300;font-size:clamp(34px,6vw,58px);line-height:1.05;letter-spacing:-.03em;margin:28px 0 12px}}
p,small{{color:#b9b5c6}}ol,ul{{list-style:none;padding:0;margin:0}}ol{{margin-top:44px}}
ol>li{{border-top:1px solid #2b2b3a;padding:26px 0}}a{{color:inherit}}
ol a{{display:flex;gap:24px;align-items:center;text-decoration:none}}ol a:hover strong{{text-decoration:underline}}
b{{font-weight:200;font-size:72px;line-height:1;width:84px;flex:none;color:#7cc8ee}}li:first-child>a b{{color:#ff8a66}}
strong{{display:block;font-weight:400;font-size:22px;line-height:1.25}}small{{font-size:15px}}
ul{{margin:12px 0 0 108px}}ul li{{padding:3px 0}}
@media(max-width:560px){{ul{{margin-left:0}}b{{width:52px;font-size:56px}}}}
.top{{display:flex;justify-content:space-between;align-items:center;gap:16px}}
nav{{display:flex;border:1px solid #2b2b3a;border-radius:12px;padding:4px}}nav a{{width:44px;line-height:44px;text-align:center;border-radius:9px;text-decoration:none;color:#b9b5c6;font-size:15px}}nav [aria-current]{{background:#272736;color:#f4f1f7}}
:focus-visible{{outline:2px solid #7cc8ee;outline-offset:3px}}
</style></head><body><script src="/fondo.js" data-hueco="860"></script><main>
<div class="top"><a href="{base[l]}">{volver}</a><nav aria-label="{idioma}">{nav}</nav></div>
<h1>{h1}</h1>
<p>{intro}</p>
<ol>{rows}</ol>
</main>
<script>document.querySelectorAll("nav a").forEach(a=>a.onclick=()=>{{try{{localStorage.setItem("fm-l",a.dataset.l)}}catch{{}}}})</script>
</body></html>
""")


def nueva(texto, titulo, cambios):
    db = json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
    n = db[0]["n"] if db else 0
    if n:
        old = HOME.read_text(encoding="utf-8")
        old = re.sub(r'<link rel="(canonical|alternate)"[^>]*>\n?', "", old)
        put(R / f"v{n}" / "index.html", old if 'name="robots"' in old else old.replace("<title>", NOINDEX + "<title>", 1))
    texto = re.sub(r"<!--V-->.*?<!--/V-->", f"<!--V-->{n + 1}<!--/V-->", texto).replace(NOINDEX, "")
    put(HOME, texto)
    db.insert(0, {"n": n + 1, "fecha": datetime.date.today().strftime("%d/%m/%Y"), "titulo": multi(titulo), "cambios": [multi(c) for c in cambios]})
    put(DB, json.dumps(db, ensure_ascii=False, indent=2) + "\n")
    idiomas()
    historial(db)
    corto = titulo.split('|')[0].strip()
    print(f'Versión {n + 1} lista. Para publicarla:\n  git add -A && git commit -m "v{n + 1}: {corto}" && git push')


a = sys.argv[1:]
if a[:1] == ["nueva"] and len(a) >= 3:
    nueva(pathlib.Path(a[1]).read_text(encoding="utf-8"), a[2], a[3:])
elif a[:1] == ["restaurar"] and len(a) == 2 and (R / f"v{int(a[1])}" / "index.html").exists():
    nueva((R / f"v{int(a[1])}" / "index.html").read_text(encoding="utf-8"), f"Vuelta a la versión {a[1]}|Back to version {a[1]}|Ritorno alla versione {a[1]}", [f"Se recupera la versión {a[1]} en portada.|Version {a[1]} is restored as the home page.|La versione {a[1]} torna in prima pagina."])
elif a == ["idiomas"]:
    idiomas()
    historial(json.loads(DB.read_text(encoding="utf-8")))
else:
    sys.exit(__doc__)
