#!/usr/bin/env python3
"""Chaos monkey: breaks and attacks a copy of the site to prove that the defences react.

  python3 tools/chaos.py [seed]

Everything happens in temporary copies served from this machine. Nothing is ever sent to
the live site or to GitHub's servers, whose rules forbid stress tests.
Needs Pillow, Playwright and Chrome. Exits with 1 if any defence stays silent.
"""
import contextlib, functools, http.server, json, os, pathlib, random, shutil, subprocess, sys, tempfile, threading
from PIL import Image
from playwright.sync_api import sync_playwright

R = pathlib.Path(__file__).resolve().parent.parent
experiments = []


def experiment(title):
    def add(f):
        experiments.append((title, f))
        return f
    return add


def run(site, tool, *args, **env):
    p = subprocess.run([sys.executable, f"tools/{tool}.py", *args], cwd=site, capture_output=True, text=True, env={**os.environ, "PRIVATE_WORDS": "", **env}, timeout=120)
    return p.returncode, p.stdout + p.stderr


def edit(path, change):
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class Handler(http.server.SimpleHTTPRequestHandler):
    broken = ()

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.split("?")[0] in self.broken:
            return self.send_error(503)
        super().do_GET()


@contextlib.contextmanager
def serve(site, broken=()):
    handler = type("H", (Handler,), {"broken": broken})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(handler, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()


def visit(site, chrome, suppliers=None, script=None, path="/"):
    """Opens the page like a visitor would. Outside requests never leave: they fail or get a fake answer."""
    with serve(site) as base:
        page = chrome.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def route(r):
            if r.request.url.startswith(base):
                r.continue_()
            elif suppliers:
                r.fulfill(body=suppliers, content_type="text/javascript", headers={"access-control-allow-origin": "*"})
            else:
                r.abort()
        page.route("**/*", route)
        page.goto(base + path)
        page.wait_for_timeout(2500)
        result = {"errors": errors, "title": page.locator("h1").inner_text().strip(), "hacked": page.evaluate("window.hacked === true")}
        if script:
            result["script"] = page.evaluate(script)
        page.close()
        return result


@experiment("A private word slips into a blog post")
def private_word(site, chrome):
    edit(site / "content/blog/ise-2027.json", lambda d: d.update(text=d["text"] + "\n\nWritten by Zóltan Quiroga"))
    code, out = run(site, "check", PRIVATE_WORDS="zoltan quiroga")
    return code == 1 and "private word" in out and "quiroga" not in out.lower(), "publication stopped, word not revealed"


@experiment("An email address is published by mistake")
def email(site, chrome):
    edit(site / "content/home.json", lambda d: d.update(intro="Write to someone@example.com"))
    run(site, "build", "build")
    code, out = run(site, "check")
    return code == 1 and "email address" in out, "publication stopped"


@experiment("A photo carries its GPS position")
def gps(site, chrome):
    photo = site / "photos/holiday.jpg"
    exif = Image.Exif()
    exif.get_ifd(0x8825).update({1: "N", 2: (40.0, 25.0, 0.0), 3: "W", 4: (3.0, 42.0, 0.0)})
    Image.new("RGB", (2400, 1800), "navy").save(photo, exif=exif)
    before = run(site, "check")
    run(site, "photos")
    with Image.open(photo) as im:
        clean = not im.getexif() and max(im.size) == 1600
    return before[0] == 1 and clean, "detected, stripped and resized"


@experiment("Malicious code is pasted in the editor")
def xss(site, chrome):
    evil = "<script>window.hacked=true</script><img src=x onerror=\"window.hacked=true\"> [click](javascript:window.hacked=true)"
    edit(site / "content/blog/ise-2027.json", lambda d: d.update(title="Post " + evil, summary=evil, text=evil))
    edit(site / "content/people.json", lambda d: d.append({"name": evil, "description": evil, "links": [{"text": evil, "url": "javascript:window.hacked=true"}]}))
    run(site, "build", "build")
    home, post = visit(site, chrome), visit(site, chrome, path="/blog/ise-2027/")
    links = "javascript:" in "".join(x for x in (site / "blog/ise-2027/index.html").read_text().split("href=")[1:] if x.startswith('"javascript:'))
    return not (home["hacked"] or post["hacked"] or links or home["errors"]), "shown as text, never executed"


@experiment("Someone adds a script to a published page")
def tampered(site, chrome):
    page = site / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", "<script>window.hacked=true</script></body>"), encoding="utf-8")
    code, out = run(site, "check")
    return code == 1 and not visit(site, chrome)["hacked"], "blocked by the browser and caught by the check"


@experiment("The analytics supplier is hacked")
def supplier_hacked(site, chrome):
    result = visit(site, chrome, suppliers="window.hacked=true")
    return not result["hacked"] and result["title"] == "Morenovf", "altered script refused, site intact"


@experiment("Every external supplier goes down")
def suppliers_down(site, chrome):
    result = visit(site, chrome, script="(document.querySelector('#l1').click(), document.documentElement.lang + document.querySelectorAll('.card').length)")
    return not result["errors"] and result["title"] == "Morenovf" and result["script"].startswith("en") and int(result["script"][2:]) > 5, "site works without them"


@experiment("The live pages are replaced")
def defaced(site, chrome):
    copy = site.parent / "live"
    shutil.copytree(site, copy)
    (copy / "en/index.html").write_text("<h1>Hacked</h1>")
    with serve(copy) as base:
        code, out = run(site, "monitor", MONITOR_BASE=base)
    failed = [json.loads(x)["target"] for x in out.splitlines() if x.startswith("{") and not json.loads(x)["ok"]]
    return code == 1 and failed == ["/en/"], "monitor points to the exact page"


@experiment("The server returns errors")
def outage(site, chrome):
    with serve(site, broken=("/", "/blog/")) as base:
        code, out = run(site, "monitor", MONITOR_BASE=base)
    return code == 1 and out.count('"status": 503') == 2, "monitor raises the alarm"


@experiment("The editor saves a broken file")
def corrupt(site, chrome):
    before = (site / "index.html").read_bytes()
    victim = random.choice(["home", "people", "certifications"])
    path = site / f"content/{victim}.json"
    path.write_text(path.read_text(encoding="utf-8")[:-20], encoding="utf-8")
    code, _ = run(site, "build", "build")
    return code != 0 and (site / "index.html").read_bytes() == before, f"{victim}.json rejected, previous page kept"


@experiment("Content is saved half empty")
def empty(site, chrome):
    edit(site / "content/blog/ise-2027.json", lambda d: d.update(summary="", photo="", text="", english=None, italian={}))
    edit(site / "content/people.json", lambda d: d.append({"name": "Someone", "description": "", "links": None}))
    code, _ = run(site, "build", "build")
    result = visit(site, chrome)
    return code == 0 and not result["errors"] and result["title"] == "Morenovf", "page still works"


@experiment("The monkey deletes a photo")
def lost_photo(site, chrome):
    victim = random.choice(sorted((site / "photos").glob("*.jpg")))
    victim.unlink()
    code, _ = run(site, "build", "build")
    result = visit(site, chrome, path="/blog/ise-2027/")
    return code == 0 and not result["errors"] and "ISE" in result["title"], f"{victim.name} missing, article still readable"


seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6)
random.seed(seed)
random.shuffle(experiments)
rows = []
with sync_playwright() as p:
    chrome = p.chromium.launch(executable_path=os.environ.get("CHROME")) if os.environ.get("CHROME") else p.chromium.launch(channel="chrome")
    for title, f in experiments:
        with tempfile.TemporaryDirectory() as tmp:
            site = pathlib.Path(tmp) / "site"
            shutil.copytree(R, site, ignore=shutil.ignore_patterns("__pycache__"))
            try:
                ok, detail = f(site, chrome)
            except Exception as e:
                ok, detail = False, f"{type(e).__name__}: {e}"[:200]
        rows.append((ok, title, detail if ok else f"NOT CONTAINED. {'' if ':' not in detail else detail}"))
        print("PASS" if ok else "FAIL", title, "->", rows[-1][2], flush=True)
    chrome.close()
held = sum(r[0] for r in rows)
print(f"{held} of {len(rows)} defences held. Seed {seed}")
if os.environ.get("GITHUB_STEP_SUMMARY"):
    table = "\n".join(f"| {'✅' if ok else '❌'} | {t} | {d.replace('|', '/')} |" for ok, t, d in rows)
    pathlib.Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(f"## 🐒 {held} of {len(rows)} defences held\n\nSeed `{seed}`\n\n| | Attack or failure | Result |\n|---|---|---|\n{table}\n", encoding="utf-8")
sys.exit(held != len(rows))
