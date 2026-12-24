#!/usr/bin/env python3
"""Control de versiones de la web.

  python3 herramientas/version.py nueva pagina.html "Título" "Cambio 1" "Cambio 2"
      Los textos pueden llevar traducción: "español|English|italiano".
      Guarda la portada actual en /vN/ y publica pagina.html como versión N+1.
  python3 herramientas/version.py restaurar N
      Vuelve a poner la versión N en portada (como una versión nueva, sin borrar nada).
  python3 herramientas/version.py idiomas
      Regenera /en/, /it/, /blog/ y /versiones/ tras editar index.html o contenido/ a mano.
"""
import datetime, html, json, math, pathlib, re, shutil, struct, sys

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
figure{margin:34px 0}figure img{display:block;width:100%;height:auto;border-radius:12px;background:#12121b}figure.alta img{max-width:440px}h3{font-weight:400;font-size:21px;margin:32px 0 8px}ol{margin:0 0 20px;padding-left:24px}blockquote{margin:28px 0;padding-left:20px;border-left:2px solid #ff8a66;color:#b9b5c6}pre{overflow-x:auto;padding:16px;border-radius:12px;background:#12121b;font-size:15px}code{font-size:.9em}hr{border:0;border-top:1px solid #2b2b3a;margin:36px 0}figcaption{font-size:15px;line-height:1.5;color:#b9b5c6;margin-top:10px}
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


def enlinea(x):
    """**negrita**, *cursiva*, `código` y [enlaces](url). Nunca deja pasar HTML."""
    x = re.sub(r"\\([!-/:-@\[-`{-~])", lambda m: f"&#{ord(m[1])};", x.replace("&nbsp;", " "))
    x = re.sub(r"&amp;#(\d+);", r"&#\1;", html.escape(x)).replace("&lt;br&gt;", "<br>").replace("&lt;br /&gt;", "<br>")
    x = re.sub(r"\[([^]]+)\]\(((?:https://|/|mailto:)[^)\s]*)(?: &quot;.*?&quot;)?\)", r'<a href="\2">\1</a>', x)
    x = re.sub(r"`([^`]+)`", r"<code>\1</code>", x)
    x = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", x)
    return re.sub(r"(?<![\w*])[*_](\S(?:.*?\S)?)[*_](?![\w*])", r"<i>\1</i>", re.sub(r"<[^>]*>", lambda m: m[0].replace("_", "&#95;").replace("*", "&#42;"), x))


def medidas(src):
    """Ancho y alto de una foto del repositorio, para que la página no salte al cargar."""
    try:
        b = (R / src.lstrip("/")).read_bytes()
        if b[:4] == b"\x89PNG":
            return struct.unpack(">II", b[16:24])
        i = 2
        while b[:2] == b"\xff\xd8" and i < len(b) - 9:
            if b[i + 1] in range(0xC0, 0xD0) and b[i + 1] not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    except (OSError, struct.error, IndexError):
        pass


def foto(src, alt="", pie=""):
    if not re.fullmatch(r"(?:/|https://)[^\s\"<>]+", src or ""):
        return ""
    m = medidas(src)
    d = f' width="{m[0]}" height="{m[1]}"' if m else ""
    c = ' class="alta"' if m and m[1] > m[0] else ""
    return f'<figure{c}><img src="{src}" alt="{html.escape(alt)}"{d} loading="lazy" decoding="async">{f"<figcaption>{enlinea(pie)}</figcaption>" if pie.strip() else ""}</figure>'


def bloques(texto):
    """Markdown sencillo, como el que guarda el editor: títulos, listas, citas, código y fotos.
    El texto escrito justo debajo de una foto es su pie."""
    out = []
    for t in re.split(r"\n\s*\n", (texto or "").replace("\r", "").strip()):
        t = t.strip()
        if not t:
            continue
        m = re.match(r"!\[([^]]*)\]\(<?([^)\s>]+)>?(?: \"([^\"]*)\")?\)\s*", t)
        if m:
            out.append(foto(m[2], m[1], t[m.end():].replace("\n", " ") or m[3] or ""))
        elif h := re.match(r"(#{1,4}) +(.*)", t):
            n = min(3, max(2, len(h[1])))
            out.append(f"<h{n}>{enlinea(h[2])}</h{n}>")
            if resto := t[h.end():].strip():
                out.append(bloques(resto))
        elif re.match(r"(?:[-*+]|\d+[.)]) +", t):
            tag = "ol" if t[0].isdigit() else "ul"
            li = [" ".join(x.split()) for x in re.split(r"(?:^|\n) *(?:[-*+]|\d+[.)]) +", t)[1:]]
            linea = "".join(f"<li>{enlinea(x)}</li>" for x in li)
            if out and out[-1].startswith(f"<{tag}>"):
                out[-1] = out[-1][:-5] + linea + f"</{tag}>"  # listas con líneas en blanco entre puntos
            else:
                out.append(f"<{tag}>{linea}</{tag}>")
        elif t.startswith(">"):
            out.append("<blockquote>" + enlinea(re.sub(r"^> ?", "", t, flags=re.M)) + "</blockquote>")
        elif t.startswith("```"):
            out.append("<pre><code>" + html.escape(re.sub(r"^```.*\n|\n?```$", "", t)) + "</code></pre>")
        elif re.fullmatch(r"[-*_]{3,}", t):
            out.append("<hr>")
        else:
            out.append(f"<p>{enlinea(t)}</p>")
    return "\n".join(out)


CONT = R / "contenido"
lee = lambda f, vacio: json.loads(f.read_text(encoding="utf-8")) if f.exists() else vacio


def idioma(d, campo):
    """{'es':…, 'en':…, 'it':…} de un campo. Si falta una traducción, vale el español."""
    es = d.get(campo) or ""
    return {"es": es, "en": (d.get("ingles") or {}).get(campo) or es, "it": (d.get("italiano") or {}).get(campo) or es}


def suelto(d, campo):
    """Igual, para fichas de una línea donde 'ingles' e 'italiano' son texto."""
    es = d.get(campo) or ""
    return {"es": es, "en": d.get("ingles") or es, "it": d.get("italiano") or es}


def entradas():
    hoy = []
    for f in sorted((CONT / "blog").glob("*.json")):
        d = lee(f, {})
        if d.get("publicada") is False or not d.get("titulo"):
            continue
        hoy.append({"slug": re.sub(r"[^a-z0-9-]+", "-", f.stem.lower()).strip("-"), "fecha": str(d.get("fecha") or datetime.date.today())[:10], "foto": d.get("foto") or "", "titulo": idioma(d, "titulo"), "resumen": idioma(d, "resumen"), "texto": idioma(d, "texto")})
    return sorted(hoy, key=lambda p: p["fecha"], reverse=True)


def t3(v):
    limpio = lambda l: html.escape(" ".join(tr(v, l).replace("|", "/").split()))
    return f'data-t="{limpio("en")}|{limpio("it")}">{limpio("es")}'


def portada():
    """Pasa a la portada lo que se edita en contenido/."""
    s, e = HOME.read_text(encoding="utf-8"), html.escape
    def pon(m, x):
        nonlocal s
        s = re.sub(f"<!--{m}-->.*?<!--/{m}-->", lambda _: f"<!--{m}-->{x}<!--/{m}-->", s, flags=re.S)
    d = lee(CONT / "portada.json", {})
    pon("P", f'<p class="role" {t3(idioma(d, "lema"))}</p>\n<p class="soft" style="margin-top:10px" {t3(idioma(d, "presentacion"))}</p>')
    pon("C", "".join(f'<li>{e(c["nombre"])}' + (f"<small {t3(suelto(c, 'detalle'))}</small>" if c.get("detalle") else "") + "</li>" for c in lee(CONT / "certificaciones.json", []) if c.get("nombre")))
    enl = lambda x: "".join(f'<a href="{e(a["url"])}" target="_blank" rel="noopener">{e(a.get("texto") or a["url"])}</a>' for a in x or [] if str(a.get("url") or "").startswith("https://"))
    pon("R", "".join(f'<li><b>{e(r["nombre"])}</b><span {t3(suelto(r, "descripcion"))}</span><div>{enl(r.get("enlaces"))}</div></li>' for r in lee(CONT / "referentes.json", []) if r.get("nombre")))
    tr_ = [d for d in (lee(f, {}) for f in (CONT / "trabajos").glob("*.json")) if d.get("titulo") and d.get("publicado") is not False]
    tr_.sort(key=lambda d: str(d.get("fecha") or ""), reverse=True)
    fichas = "".join(f'<li>{foto(d.get("foto"), d["titulo"])}<h3 {t3(idioma(d, "titulo"))}</h3>' + (f'<p class="pap" {t3(idioma(d, "papel"))}</p>' if d.get("papel") else "") + (f'<p {t3(idioma(d, "descripcion"))}</p>' if d.get("descripcion") else "") + (f'<p class="eq">{e(d["equipo"])}</p>' if d.get("equipo") else "") + enl([{"url": d.get("enlace"), "texto": "Ver más"}] if d.get("enlace") else []).replace('">Ver más', '" data-t="See more|Vedi di più">Ver más') + "</li>" for d in tr_)
    pon("T", f"""<style>
.trab{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:36px 28px;margin-top:44px!important}}.trab figure{{margin:0 0 18px}}.trab img{{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;border-radius:14px;background:var(--up)}}
.trab p{{color:var(--soft);margin-top:8px}}.trab .pap{{color:var(--coral);margin-top:4px}}.trab .eq{{font-size:15px;border-top:1px solid var(--line);padding-top:10px;margin-top:14px}}.trab a{{display:inline-block;margin-top:12px}}
</style>
<section id="trabajos" data-n="Trabajos|Work|Lavori">
<h2 class="split" data-t="Recent work|Lavori recenti">Trabajos recientes</h2>
<ul class="trab">{fichas}</ul>
</section>""" if fichas else "")
    pon("N", '<a href="#trabajos" data-t="Work|Lavori">Trabajos</a>' if fichas else "")
    HOME.write_text(s, encoding="utf-8")


def blog():
    """Crea /blog/ en los tres idiomas y pone las tres últimas entradas en la portada."""
    s = HOME.read_text(encoding="utf-8")
    if "<!--B-->" not in s:
        return
    e = html.escape
    posts = entradas()
    for b in (R / "blog", R / "en" / "blog", R / "it" / "blog"):
        shutil.rmtree(b, ignore_errors=True)  # así también desaparecen las entradas borradas
    pre = {"es": "", "en": "/en", "it": "/it"}
    for l in LANGS:
        volver, todas, intro, idioma = BLOG[l]

        def pagina(ruta, titulo, desc, cuerpo, atras, portadilla=""):
            nav = "".join(f'<a href="{pre[k]}{ruta}" lang="{k}" data-l="{n}"{" aria-current=page" if k == l else ""}>{k.upper()}</a>' for n, k in enumerate(LANGS))
            alt = "".join(f'<link rel="alternate" hreflang="{k}" href="{SITE[:-1]}{pre[k]}{ruta}">\n' for k in LANGS)
            put(R / (pre[l] + ruta).strip("/") / "index.html", f"""<!DOCTYPE html>
<html lang="{l}"><head><meta charset="utf-8"><title>{e(titulo)} · Morenovf</title>
<meta name="description" content="{e(desc)}"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{SITE[:-1]}{portadilla or '/compartir.png'}"><meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{SITE[:-1]}{pre[l]}{ruta}">
{alt}<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@200;300;400;500&display=swap">
<style>{CSS_BLOG}</style></head><body><script src="/fondo.js" data-hueco="720"></script><main>
<div class="top"><a href="{atras[0]}">{atras[1]}</a><nav aria-label="{idioma}">{nav}</nav></div>
{cuerpo}
</main>
<script>document.querySelectorAll("nav a").forEach(a=>a.onclick=()=>{{try{{localStorage.setItem("fm-l",a.dataset.l)}}catch{{}}}})</script>
<script data-goatcounter="https://morenovf.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</body></html>
""")

        filas = "".join(f'<li><a href="{pre[l]}/blog/{p["slug"]}/"><time datetime="{p["fecha"]}">{fecha(p["fecha"], l)}</time><strong>{e(tr(p["titulo"], l))}</strong><span>{e(tr(p["resumen"], l))}</span></a></li>' for p in posts)
        pagina("/blog/", "Blog", intro, f'<h1>Blog</h1>\n<p>{intro}</p>\n<ul class="list">{filas}</ul>', (pre[l] + "/", volver))
        for p in posts:
            t = tr(p["titulo"], l)
            pagina(f'/blog/{p["slug"]}/', t, tr(p["resumen"], l), f'<article><h1>{e(t)}</h1>\n<time datetime="{p["fecha"]}">{fecha(p["fecha"], l)}</time>\n{onda()}\n' + bloques(tr(p["texto"], l)) + "</article>", (pre[l] + "/blog/", todas), p.get("foto", ""))
    items = "".join(f'<li><a href="/blog/{p["slug"]}/" data-h="/blog/{p["slug"]}/"><small {t3({k: fecha(p["fecha"], k) for k in LANGS})}</small><b {t3(p["titulo"])}</b><span {t3(p["resumen"])}</span></a></li>' for p in posts[:3])
    HOME.write_text(re.sub(r"<!--B-->.*?<!--/B-->", lambda m: f"<!--B-->{items}<!--/B-->", s, flags=re.S), encoding="utf-8")


def idiomas():
    portada()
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
<script data-goatcounter="https://morenovf.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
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
