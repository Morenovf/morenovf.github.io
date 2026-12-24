#!/usr/bin/env python3
"""Checks the live site from outside: availability, speed, integrity, certificate and suppliers.

Prints one JSON line per check (the log) and a summary table in GitHub Actions.
Exits with 1 if something needs attention.
"""
import datetime, hashlib, json, os, pathlib, re, socket, ssl, sys, time, urllib.error, urllib.request

R = pathlib.Path(__file__).resolve().parent.parent
HOST = "morenovf.github.io"
BASE = os.environ.get("MONITOR_BASE", f"https://{HOST}")  # tools/chaos.py points it to a local copy
LOCAL = "MONITOR_BASE" in os.environ
rows = []


def log(check, target, ok, **data):
    row = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "check": check, "target": target, "ok": ok, **data}
    rows.append(row)
    print(json.dumps(row), flush=True)


def get(url):
    t = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "morenovf-monitor", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read(), round((time.monotonic() - t) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, b"", round((time.monotonic() - t) * 1000)
    except OSError as e:
        return 0, str(e).encode(), round((time.monotonic() - t) * 1000)


# Availability and integrity: what visitors get must be exactly what is in the repository
sha = lambda b: hashlib.sha256(b).hexdigest()[:16]
pages = sorted(f for f in R.rglob("index.html") if not re.match(r"v\d+$", f.parent.name))
for f in [*pages, R / "background.js", R / "robots.txt", R / ".well-known" / "security.txt"]:
    path = f.relative_to(R).as_posix().removesuffix("index.html")
    for attempt in range(1 if LOCAL else 4):  # a deployment may be in progress, or an old copy cached
        status, body, ms = get(f"{BASE}/{path}?monitor={int(time.time())}")
        same = body == f.read_bytes()
        if status == 200 and same:
            break
        time.sleep(0 if LOCAL or attempt == 3 else 45)
    log("page", "/" + path, status == 200 and same, status=status, ms=ms, sha256=sha(body), matches_repository=same)

if LOCAL:
    sys.exit(not all(r["ok"] for r in rows))

# Certificate
try:
    with socket.create_connection((HOST, 443), 20) as s, ssl.create_default_context().wrap_socket(s, server_hostname=HOST) as t:
        days = int((ssl.cert_time_to_seconds(t.getpeercert()["notAfter"]) - time.time()) / 86400)
    log("certificate", HOST, days > 10, days_left=days)
except OSError as e:
    log("certificate", HOST, False, error=str(e))

# Suppliers: the site depends on them, but does not break if they fail
for url in ("https://gc.zgo.at/count.v5.js", "https://w.soundcloud.com/player/api.js"):
    status, _, ms = get(url)
    log("supplier", url, status == 200, status=status, ms=ms)

# security.txt has an expiry date by design
expires = re.search(r"Expires: (\S+)", (R / ".well-known" / "security.txt").read_text())[1]
left = (datetime.datetime.fromisoformat(expires) - datetime.datetime.now(datetime.timezone.utc)).days
log("security.txt", "Expires", left > 30, days_left=left)

table = "| | Check | Target | Detail |\n|---|---|---|---|\n" + "\n".join(
    f"| {'✅' if r['ok'] else '❌'} | {r['check']} | `{r['target']}` | {', '.join(f'{k}: {v}' for k, v in r.items() if k not in ('time', 'check', 'target', 'ok'))} |" for r in rows)
for var, text in (("GITHUB_STEP_SUMMARY", table), ("REPORT", "\n".join(x for x in table.splitlines() if "✅" not in x))):
    if os.environ.get(var):
        pathlib.Path(os.environ[var]).write_text(text + "\n", encoding="utf-8")
sys.exit(not all(r["ok"] for r in rows))
