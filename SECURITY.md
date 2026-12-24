# Security

## Reporting a problem

Write through the [contact form](https://morenovf.github.io/en/#contacto). Please do not open a public issue with the details.

## Scope

A static website with no server, database, user accounts or cookies of its own. The assets worth protecting are the content, the publishing pipeline, the GitHub account and the owner's privacy.

## Controls

Measures chosen using ISO/IEC 27001:2022 Annex A as a reference. **This is not a certification**: ISO 27001 certifies the management system of an organisation, not a website.

| Annex A | Measure | Evidence |
|---|---|---|
| 5.21, 5.22 Suppliers | External scripts limited to two hosts. The analytics script is pinned by hash, the font is self-hosted | `tools/build.py`, `tools/monitor.py` |
| 5.24, 5.26 Incidents | Failures open an issue, which closes when the site recovers | `.github/workflows/monitor.yml` |
| 8.2 Privileged access | Workflows start with no permissions and each job gets only what it needs | `.github/workflows/` |
| 8.8 Vulnerabilities | CodeQL on every code change and weekly, Dependabot monthly | `.github/workflows/codeql.yml`, `.github/dependabot.yml` |
| 8.9 Configuration | Everything is code. Actions pinned by commit, Python packages by hash | `.github/`, `tools/requirements.txt` |
| 8.12 Data leakage | Publication stops if private words, email addresses or hidden photo data are found | `tools/check.py` |
| 8.13 Backup | Full history in Git, previous designs kept as versions | `versions.json` |
| 8.15 Logging | Every change is a commit, every build and check is a workflow run | Git history, Actions |
| 8.16 Monitoring | Every six hours: availability, response time, certificate, suppliers and integrity | `tools/monitor.py` |
| 8.26, 8.28 Secure code | Content Security Policy with hashed inline scripts, editor HTML always escaped | `tools/build.py` |
| 8.29 Security testing | A chaos monkey attacks a disposable copy every week: injected code, leaked data, hacked or missing suppliers, defaced pages and broken files | `tools/chaos.py` |
| 8.32 Change management | Automatic checks before each publication, any version can be restored | `.github/workflows/web.yml` |

## Testing

Tests run only against local copies. Please do not run load, denial of service or intrusive scans against the live site: its servers belong to GitHub, whose rules forbid them.

## Known limits

- GitHub Pages does not allow custom HTTP headers. The policy travels inside each page, which cannot prevent the site from being framed by another one.
- The SoundCloud player script cannot be pinned by hash because it changes without notice. It only loads after a visitor interacts with the page.
- Inline styles are allowed.
- `robots.txt` asks AI crawlers to stay out, but complying is voluntary. Real blocking needs a proxy in front of the site, and the repository is public anyway.
- The checks run before the pages are generated, but content saved in the editor is already public in the repository.
- Workflow logs expire according to GitHub's retention period. The Git history does not.

## Review

Once a year, or after an incident: this table, the applications with access to the GitHub account and the expiry date of `.well-known/security.txt`.
