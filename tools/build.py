#!/usr/bin/env python3
"""Builds the website and manages its versions.

  python3 tools/build.py build
      Rebuilds /en/, /it/, /blog/ and /versions/ after editing index.html or content/.
  python3 tools/build.py new page.html "Title" "Change 1" "Change 2"
      Texts can carry translations: "español|English|italian".
      Saves the current home page to /vN/ and publishes page.html as version N+1.
  python3 tools/build.py restore N
      Brings version N back as the home page (as a new version, nothing is deleted).
"""
import base64, datetime, hashlib, html, json, math, pathlib, re, shutil, struct, sys

R = pathlib.Path(__file__).resolve().parent.parent
DB, HOME = R / "versions.json", R / "index.html"
SITE = "https://morenovf.github.io/"
NOINDEX = '<meta name="robots" content="noindex">\n'
DESC = {
    "en": "Morenovf. Sound and technology for live events. Networked audio, systems and cloud.",
    "it": "Morenovf. Suono e tecnologia per eventi dal vivo. Audio in rete, sistemi e cloud.",
}
OG = {"en": "Sound and technology for live events", "it": "Suono e tecnologia per eventi dal vivo"}

FONT = '@font-face{font-family:Outfit;src:url(/fonts/outfit.woff2) format("woff2");font-weight:100 900;font-display:swap}'

# Everything a page may load or contact. Anything not listed here is blocked by the browser.
CSP = {
    "default-src": "'none'",
    "script-src": "https://gc.zgo.at https://w.soundcloud.com",  # plus own files and the hash of each inline script
    "style-src": "'self' 'unsafe-inline'",
    "font-src": "'self'",
    "img-src": "'self' data: https:",
    "media-src": "'self'",
    "connect-src": "'self' https://morenovf.goatcounter.com https://api.web3forms.com https://wave.sndcdn.com",
    "frame-src": "https://w.soundcloud.com",
    "form-action": "'self'",
    "base-uri": "'none'",
}


def secure(page):
    """Adds the Content Security Policy, allowing only the inline scripts the page has right now."""
    page = re.sub(r'\n<meta http-equiv="Content-Security-Policy"[^>]*>\n<meta name="referrer"[^>]*>', "", page)
    hashes = ["'sha256-" + base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() + "'" for x in re.findall(r"<script>(.*?)</script>", page, re.S)]
    policy = "; ".join(f"{k} " + ("'self' " + " ".join(dict.fromkeys(hashes)) + " " if k == "script-src" else "") + v for k, v in CSP.items())
    return page.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{policy}">\n<meta name="referrer" content="strict-origin-when-cross-origin">', 1)


def secure_all():
    for f in R.rglob("index.html"):
        f.write_text(secure(f.read_text(encoding="utf-8")), encoding="utf-8")


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


MONTHS = {
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
    "en": "January February March April May June July August September October November December".split(),
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(),
}
BLOG = {
    "es": ("Volver a la web", "Todas las entradas", "Notas sobre sonido, redes y eventos.", "Idioma"),
    "en": ("Back to the website", "All posts", "Notes on sound, networks and events.", "Language"),
    "it": ("Torna al sito", "Tutti gli articoli", "Appunti su suono, reti ed eventi.", "Lingua"),
}
BLOG_CSS = FONT + """
:root{color-scheme:dark}*{box-sizing:border-box;min-width:0}
body{margin:0;background:#07070c;color:#f4f1f7;font:300 19px/1.65 Outfit,system-ui,sans-serif}
main{max-width:720px;margin:auto;padding:clamp(28px,6vw,72px) 20px 96px}a{color:#7cc8ee;text-underline-offset:.18em}
.top{display:flex;justify-content:space-between;align-items:center;gap:16px;font-size:17px}.top>a{color:inherit}
nav{display:flex;border:1px solid #2b2b3a;border-radius:12px;padding:4px}nav a{width:44px;line-height:44px;text-align:center;border-radius:9px;text-decoration:none;color:#b9b5c6;font-size:15px}nav [aria-current]{background:#272736;color:#f4f1f7}
h1{font-weight:200;font-size:clamp(42px,9vw,84px);line-height:1.02;letter-spacing:-.04em;margin:52px 0 14px;text-wrap:balance}
time{display:block;color:#b9b5c6;font-size:17px}svg{display:block;width:100%;height:72px;margin:38px 0 34px}
h2{font-weight:400;font-size:27px;line-height:1.25;letter-spacing:-.015em;margin:44px 0 10px}p{margin:0 0 20px;max-width:64ch}ul{margin:0 0 20px;padding-left:22px}li{margin:8px 0}li::marker{color:#ff8a66}b{font-weight:500}
figure{margin:34px 0}figure img{display:block;width:100%;height:auto;border-radius:12px;background:#12121b}figure.tall img{max-width:440px}h3{font-weight:400;font-size:21px;margin:32px 0 8px}ol{margin:0 0 20px;padding-left:24px}blockquote{margin:28px 0;padding-left:20px;border-left:2px solid #ff8a66;color:#b9b5c6}pre{overflow-x:auto;padding:16px;border-radius:12px;background:#12121b;font-size:15px}code{font-size:.9em}hr{border:0;border-top:1px solid #2b2b3a;margin:36px 0}figcaption{font-size:15px;line-height:1.5;color:#b9b5c6;margin-top:10px}
.list{list-style:none;padding:0;margin:44px 0 0}.list li{margin:0;border-top:1px solid #2b2b3a}.list a{display:block;padding:26px 0;color:inherit;text-decoration:none}.list strong{display:block;font-weight:400;font-size:28px;line-height:1.2;margin:4px 0 8px}.list a:hover strong{text-decoration:underline}.list span{color:#b9b5c6}
:focus-visible{outline:2px solid #7cc8ee;outline-offset:3px}"""


def date(iso, l):
    d = datetime.date.fromisoformat(iso)
    return f"{MONTHS['en'][d.month - 1]} {d.day}, {d.year}" if l == "en" else f"{d.day} {'de ' if l == 'es' else ''}{MONTHS[l][d.month - 1]} {'de ' if l == 'es' else ''}{d.year}"


def spectrum():
    """Spectrum strip, drawn with code."""
    c = [(255, 138, 102), (236, 127, 192), (178, 160, 240), (124, 200, 238), (240, 220, 192)]
    out = ""
    for i in range(90):
        t = i / 89 * 3.999
        k, f = int(t), t - int(t)
        rgb = ",".join(str(round(a + (b - a) * f)) for a, b in zip(c[k], c[k + 1]))
        h = 8 + 52 * abs(math.sin(i * .37) * math.cos(i * .11)) + 12 * abs(math.sin(i * 1.9))
        out += f'<rect x="{i * 8}" y="{72 - h:.0f}" width="4.6" height="{h:.0f}" rx="2" fill="rgb({rgb})"/>'
    return f'<svg viewBox="0 0 720 72" preserveAspectRatio="none" aria-hidden="true">{out}</svg>'


def inline(x):
    """**bold**, *italic*, `code` and [links](url). Raw HTML is always escaped."""
    x = re.sub(r"\\([!-/:-@\[-`{-~])", lambda m: f"&#{ord(m[1])};", x.replace("&nbsp;", " "))
    x = re.sub(r"&amp;#(\d+);", r"&#\1;", html.escape(x)).replace("&lt;br&gt;", "<br>").replace("&lt;br /&gt;", "<br>")
    x = re.sub(r"\[([^]]+)\]\(((?:https://|/|mailto:)[^)\s]*)(?: &quot;.*?&quot;)?\)", r'<a href="\2">\1</a>', x)
    x = re.sub(r"`([^`]+)`", r"<code>\1</code>", x)
    x = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", x)
    return re.sub(r"(?<![\w*])[*_](\S(?:.*?\S)?)[*_](?![\w*])", r"<i>\1</i>", re.sub(r"<[^>]*>", lambda m: m[0].replace("_", "&#95;").replace("*", "&#42;"), x))


def image_size(src):
    """Width and height of a photo in the repository, so the page does not jump while loading."""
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


def photo(src, alt="", caption=""):
    if not re.fullmatch(r"(?:/|https://)[^\s\"<>]+", src or ""):
        return ""
    m = image_size(src)
    d = f' width="{m[0]}" height="{m[1]}"' if m else ""
    c = ' class="tall"' if m and m[1] > m[0] else ""
    return f'<figure{c}><img src="{src}" alt="{html.escape(alt)}"{d} loading="lazy" decoding="async">{f"<figcaption>{inline(caption)}</figcaption>" if caption.strip() else ""}</figure>'


def blocks(text):
    """Simple Markdown, as saved by the editor: headings, lists, quotes, code and photos.
    Text written right below a photo is its caption."""
    out = []
    for t in re.split(r"\n\s*\n", (text or "").replace("\r", "").strip()):
        t = t.strip()
        if not t:
            continue
        m = re.match(r"!\[([^]]*)\]\(<?([^)\s>]+)>?(?: \"([^\"]*)\")?\)\s*", t)
        if m:
            out.append(photo(m[2], m[1], t[m.end():].replace("\n", " ") or m[3] or ""))
        elif h := re.match(r"(#{1,4}) +(.*)", t):
            n = min(3, max(2, len(h[1])))
            out.append(f"<h{n}>{inline(h[2])}</h{n}>")
            if rest := t[h.end():].strip():
                out.append(blocks(rest))
        elif re.match(r"(?:[-*+]|\d+[.)]) +", t):
            tag = "ol" if t[0].isdigit() else "ul"
            li = [" ".join(x.split()) for x in re.split(r"(?:^|\n) *(?:[-*+]|\d+[.)]) +", t)[1:]]
            items = "".join(f"<li>{inline(x)}</li>" for x in li)
            if out and out[-1].startswith(f"<{tag}>"):
                out[-1] = out[-1][:-5] + items + f"</{tag}>"  # lists with blank lines between items
            else:
                out.append(f"<{tag}>{items}</{tag}>")
        elif t.startswith(">"):
            out.append("<blockquote>" + inline(re.sub(r"^> ?", "", t, flags=re.M)) + "</blockquote>")
        elif t.startswith("```"):
            out.append("<pre><code>" + html.escape(re.sub(r"^```.*\n|\n?```$", "", t)) + "</code></pre>")
        elif re.fullmatch(r"[-*_]{3,}", t):
            out.append("<hr>")
        else:
            out.append(f"<p>{inline(t)}</p>")
    return "\n".join(out)


CONTENT = R / "content"
load = lambda f, empty: json.loads(f.read_text(encoding="utf-8")) if f.exists() else empty


def by_language(d, field):
    """{'es':…, 'en':…, 'it':…} for a field. Missing translations fall back to Spanish."""
    es = d.get(field) or ""
    return {"es": es, "en": (d.get("english") or {}).get(field) or es, "it": (d.get("italian") or {}).get(field) or es}


def by_language_flat(d, field):
    """Same, for one-line entries where 'english' and 'italian' are plain text."""
    es = d.get(field) or ""
    return {"es": es, "en": d.get("english") or es, "it": d.get("italian") or es}


def load_posts():
    posts = []
    for f in sorted((CONTENT / "blog").glob("*.json")):
        d = load(f, {})
        if d.get("published") is False or not d.get("title"):
            continue
        posts.append({"slug": re.sub(r"[^a-z0-9-]+", "-", f.stem.lower()).strip("-"), "date": str(d.get("date") or datetime.date.today())[:10], "photo": d.get("photo") or "", "title": by_language(d, "title"), "summary": by_language(d, "summary"), "text": by_language(d, "text")})
    return sorted(posts, key=lambda p: p["date"], reverse=True)


def t3(v):
    clean = lambda l: html.escape(" ".join(tr(v, l).replace("|", "/").split()))
    return f'data-t="{clean("en")}|{clean("it")}">{clean("es")}'


def home():
    """Writes what is edited in content/ into the home page."""
    s, e = HOME.read_text(encoding="utf-8"), html.escape
    def fill(m, x):
        nonlocal s
        s = re.sub(f"<!--{m}-->.*?<!--/{m}-->", lambda _: f"<!--{m}-->{x}<!--/{m}-->", s, flags=re.S)
    d = load(CONTENT / "home.json", {})
    fill("P", f'<p class="role" {t3(by_language(d, "tagline"))}</p>\n<p class="soft" style="margin-top:10px" {t3(by_language(d, "intro"))}</p>')
    fill("C", "".join(f'<li>{e(c["name"])}' + (f"<small {t3(by_language_flat(c, 'detail'))}</small>" if c.get("detail") else "") + "</li>" for c in load(CONTENT / "certifications.json", []) if c.get("name")))
    link_list = lambda x: "".join(f'<a href="{e(a["url"])}" target="_blank" rel="noopener">{e(a.get("text") or a["url"])}</a>' for a in x or [] if str(a.get("url") or "").startswith("https://"))
    fill("R", "".join(f'<li><b>{e(r["name"])}</b><span {t3(by_language_flat(r, "description"))}</span><div>{link_list(r.get("links"))}</div></li>' for r in load(CONTENT / "people.json", []) if r.get("name")))
    works = [d for d in (load(f, {}) for f in (CONTENT / "work").glob("*.json")) if d.get("title") and d.get("published") is not False]
    works.sort(key=lambda d: str(d.get("date") or ""), reverse=True)
    cards = "".join(f'<li>{photo(d.get("photo"), d["title"])}<h3 {t3(by_language(d, "title"))}</h3>' + (f'<p class="role2" {t3(by_language(d, "role"))}</p>' if d.get("role") else "") + (f'<p {t3(by_language(d, "description"))}</p>' if d.get("description") else "") + (f'<p class="gear">{e(d["gear"])}</p>' if d.get("gear") else "") + link_list([{"url": d.get("link"), "text": "Ver más"}] if d.get("link") else []).replace('">Ver más', '" data-t="See more|Vedi di più">Ver más') + "</li>" for d in works)
    fill("T", f"""<style>
.work{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:36px 28px;margin-top:44px!important}}.work figure{{margin:0 0 18px}}.work img{{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;border-radius:14px;background:var(--up)}}
.work p{{color:var(--soft);margin-top:8px}}.work .role2{{color:var(--coral);margin-top:4px}}.work .gear{{font-size:15px;border-top:1px solid var(--line);padding-top:10px;margin-top:14px}}.work a{{display:inline-block;margin-top:12px}}
</style>
<section id="trabajos" data-n="Trabajos|Work|Lavori">
<h2 class="split" data-t="Recent work|Lavori recenti">Trabajos recientes</h2>
<ul class="work">{cards}</ul>
</section>""" if cards else "")
    fill("N", '<a href="#trabajos" data-t="Work|Lavori">Trabajos</a>' if cards else "")
    HOME.write_text(s, encoding="utf-8")


def blog():
    """Creates /blog/ in the three languages and lists the three latest posts on the home page."""
    s = HOME.read_text(encoding="utf-8")
    if "<!--B-->" not in s:
        return
    e = html.escape
    posts = load_posts()
    for b in (R / "blog", R / "en" / "blog", R / "it" / "blog"):
        shutil.rmtree(b, ignore_errors=True)  # so deleted posts disappear too
    pre = {"es": "", "en": "/en", "it": "/it"}
    for l in LANGS:
        back, all_posts, intro, lang_label = BLOG[l]

        def page(route, title, desc, body, back_link, cover=""):
            nav = "".join(f'<a href="{pre[k]}{route}" lang="{k}" data-l="{n}"{" aria-current=page" if k == l else ""}>{k.upper()}</a>' for n, k in enumerate(LANGS))
            alt = "".join(f'<link rel="alternate" hreflang="{k}" href="{SITE[:-1]}{pre[k]}{route}">\n' for k in LANGS)
            put(R / (pre[l] + route).strip("/") / "index.html", f"""<!DOCTYPE html>
<html lang="{l}"><head><meta charset="utf-8"><title>{e(title)} · Morenovf</title>
<meta name="description" content="{e(desc)}"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{SITE[:-1]}{cover or '/share.png'}"><meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{SITE[:-1]}{pre[l]}{route}">
{alt}<link rel="preload" href="/fonts/outfit.woff2" as="font" type="font/woff2" crossorigin>
<style>{BLOG_CSS}</style></head><body><script src="/background.js" data-gap="720"></script><main>
<div class="top"><a href="{back_link[0]}">{back_link[1]}</a><nav aria-label="{lang_label}">{nav}</nav></div>
{body}
</main>
<script>document.querySelectorAll("nav a").forEach(a=>a.onclick=()=>{{try{{localStorage.setItem("fm-l",a.dataset.l)}}catch{{}}}})</script>
<script data-goatcounter="https://morenovf.goatcounter.com/count" async src="https://gc.zgo.at/count.v5.js" crossorigin="anonymous" integrity="sha384-atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ"></script>
</body></html>
""")

        rows = "".join(f'<li><a href="{pre[l]}/blog/{p["slug"]}/"><time datetime="{p["date"]}">{date(p["date"], l)}</time><strong>{e(tr(p["title"], l))}</strong><span>{e(tr(p["summary"], l))}</span></a></li>' for p in posts)
        page("/blog/", "Blog", intro, f'<h1>Blog</h1>\n<p>{intro}</p>\n<ul class="list">{rows}</ul>', (pre[l] + "/", back))
        for p in posts:
            t = tr(p["title"], l)
            page(f'/blog/{p["slug"]}/', t, tr(p["summary"], l), f'<article><h1>{e(t)}</h1>\n<time datetime="{p["date"]}">{date(p["date"], l)}</time>\n{spectrum()}\n' + blocks(tr(p["text"], l)) + "</article>", (pre[l] + "/blog/", all_posts), p.get("photo", ""))
    items = "".join(f'<li><a href="/blog/{p["slug"]}/" data-h="/blog/{p["slug"]}/"><small {t3({k: date(p["date"], k) for k in LANGS})}</small><b {t3(p["title"])}</b><span {t3(p["summary"])}</span></a></li>' for p in posts[:3])
    HOME.write_text(re.sub(r"<!--B-->.*?<!--/B-->", lambda m: f"<!--B-->{items}<!--/B-->", s, flags=re.S), encoding="utf-8")


def build():
    home()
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
    "es": ("Versiones de la web", "Volver a la web", "Cada versión published se conserva para poder consultarla. Abre cualquiera para verla.", "Publicada ahora", "Idioma"),
    "en": ("Website versions", "Back to the website", "Every published version is kept for reference. Open any of them to see it.", "Live now", "Language"),
    "it": ("Versioni del sito", "Torna al sito", "Ogni versione pubblicata viene conservata per poterla consultare. Aprine una per vederla.", "Online ora", "Lingua"),
}
LANGS = list(UI)


def tr(v, l):
    """Text in language l. Missing translations fall back to Spanish."""
    return v if isinstance(v, str) else v.get(l) or v["es"]


def split_languages(text):
    """'es|en|it' -> texts by language."""
    parts = [x.strip() for x in text.split("|")]
    return dict(zip(LANGS, parts)) if len(parts) > 1 else text


def history(db):
    # With a single version there is no history to show: no pages and no footer link
    single = len(db) < 2
    for f in (HOME, R / "en" / "index.html", R / "it" / "index.html"):
        f.write_text(re.sub(r'<span id="hist"(?: hidden)?>', f'<span id="hist"{" hidden" if single else ""}>', f.read_text(encoding="utf-8")), encoding="utf-8")
    for d in (R / "versions", R / "en" / "versions", R / "it" / "versions"):
        shutil.rmtree(d, ignore_errors=True)
    if single:
        return
    e = html.escape
    base = {"es": "/", "en": "/en/", "it": "/it/"}
    for l in LANGS:
        h1, back, intro, live, lang_label = UI[l]
        rows = "".join(
            f'<li><a href="{base[l] if i == 0 else "/v%d/" % v["n"]}"><b>{v["n"]}</b><span><strong>{e(tr(v["title"], l))}</strong>'
            f'<small>{live + " · " if i == 0 else ""}{e(v["date"])}</small></span></a>'
            f'<ul>{"".join(f"<li>{e(tr(c, l))}</li>" for c in v["changes"])}</ul></li>'
            for i, v in enumerate(db))
        nav = "".join(
            f'<a href="{base[k]}versions/" lang="{k}" data-l="{n}"{" aria-current=page" if k == l else ""}>{k.upper()}</a>'
            for n, k in enumerate(LANGS))
        folder = R / "versions" if l == "es" else R / l / "versions"
        folder.mkdir(parents=True, exist_ok=True)
        put(folder / "index.html", f"""<!DOCTYPE html>
<html lang="{l}"><head><meta charset="utf-8"><title>{h1}</title>
{NOINDEX}<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preload" href="/fonts/outfit.woff2" as="font" type="font/woff2" crossorigin>
<style>
{FONT}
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
</style></head><body><script src="/background.js" data-gap="860"></script><main>
<div class="top"><a href="{base[l]}">{back}</a><nav aria-label="{lang_label}">{nav}</nav></div>
<h1>{h1}</h1>
<p>{intro}</p>
<ol>{rows}</ol>
</main>
<script>document.querySelectorAll("nav a").forEach(a=>a.onclick=()=>{{try{{localStorage.setItem("fm-l",a.dataset.l)}}catch{{}}}})</script>
<script data-goatcounter="https://morenovf.goatcounter.com/count" async src="https://gc.zgo.at/count.v5.js" crossorigin="anonymous" integrity="sha384-atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ"></script>
</body></html>
""")


def new_version(text, title, changes):
    db = json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
    n = db[0]["n"] if db else 0
    if n:
        old = HOME.read_text(encoding="utf-8")
        old = re.sub(r'<link rel="(canonical|alternate)"[^>]*>\n?', "", old)
        put(R / f"v{n}" / "index.html", old if 'name="robots"' in old else old.replace("<title>", NOINDEX + "<title>", 1))
    text = re.sub(r"<!--V-->.*?<!--/V-->", f"<!--V-->{n + 1}<!--/V-->", text).replace(NOINDEX, "")
    put(HOME, text)
    db.insert(0, {"n": n + 1, "date": datetime.date.today().strftime("%d/%m/%Y"), "title": split_languages(title), "changes": [split_languages(c) for c in changes]})
    put(DB, json.dumps(db, ensure_ascii=False, indent=2) + "\n")
    build()
    history(db)
    secure_all()
    short = title.split('|')[-1 if title.count('|') < 2 else 1].strip()
    print(f'Version {n + 1} ready. To publish it:\n  git add -A && git commit -m "v{n + 1}: {short}" && git push')


a = sys.argv[1:]
if a[:1] == ["new"] and len(a) >= 3:
    new_version(pathlib.Path(a[1]).read_text(encoding="utf-8"), a[2], a[3:])
elif a[:1] == ["restore"] and len(a) == 2 and (R / f"v{int(a[1])}" / "index.html").exists():
    new_version((R / f"v{int(a[1])}" / "index.html").read_text(encoding="utf-8"), f"Vuelta a la versión {a[1]}|Back to version {a[1]}|Ritorno alla versione {a[1]}", [f"Se recupera la versión {a[1]} en home.|Version {a[1]} is restored as the home page.|La versione {a[1]} torna in prima page."])
elif a == ["build"]:
    build()
    history(json.loads(DB.read_text(encoding="utf-8")))
    secure_all()
else:
    sys.exit(__doc__)
