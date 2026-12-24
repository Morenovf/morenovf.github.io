#!/usr/bin/env python3
"""Checks run before every publication. If one fails, the generated pages are not published.

  python3 tools/check.py

PRIVATE_WORDS (optional, from a repository secret): one word or phrase per line that must
never appear in the site. Matches are reported without printing the word.
"""
import base64, hashlib, os, pathlib, re, subprocess, sys, unicodedata
from PIL import Image

R = pathlib.Path(__file__).resolve().parent.parent
errors = []
files = [R / f for f in subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=R, capture_output=True, text=True, check=True).stdout.splitlines()]
files = [f for f in files if f.is_file()]
name = lambda f: f.relative_to(R).as_posix()
plain = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
texts = {}
for f in files:
    try:
        texts[f] = f.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        pass

# Personal data: configured words, email addresses and hidden data in photos
words = [w for w in map(plain, os.environ.get("PRIVATE_WORDS", "").splitlines()) if w.strip()]
for f, s in texts.items():
    if any(re.search(r"(?<!\w)" + re.escape(w.strip()) + r"(?!\w)", plain(s)) for w in words):
        errors.append(f"{name(f)}: contains a private word")
    if name(f).startswith(("content/", "blog/", "en/", "it/", "index.html")) and re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", s):
        errors.append(f"{name(f)}: contains an email address")
for f in files:
    if f.suffix.lower() in (".jpg", ".jpeg", ".png"):
        with Image.open(f) as im:
            if im.getexif():
                errors.append(f"{name(f)}: has hidden data (EXIF)")

# Pages: policy present and up to date, no inline handlers, external scripts pinned
for f, s in texts.items():
    if f.name != "index.html":
        continue
    policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', s)
    if not policy:
        errors.append(f"{name(f)}: no Content Security Policy")
        continue
    for x in re.findall(r"<script>(.*?)</script>", s, re.S):
        if base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() not in policy[1]:
            errors.append(f"{name(f)}: an inline script is not in the policy, run tools/build.py build")
    if re.search(r"<[a-z][^>]*\son[a-z]+=", s):
        errors.append(f"{name(f)}: inline event handler")
    for tag in re.findall(r'<script[^>]*src="https?://[^>]*>', s):
        if "integrity=" not in tag:
            errors.append(f"{name(f)}: external script without integrity")
    if re.search(r'(?:src|href)="http://', s):
        errors.append(f"{name(f)}: insecure http:// link")

print("\n".join("FAIL " + e for e in errors) or f"OK: {len(files)} files checked, {len(words)} private words configured")
sys.exit(bool(errors))
