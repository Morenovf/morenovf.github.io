# morenovf.github.io

Personal website of Morenovf in Spanish, English and Italian: https://morenovf.github.io

## Where to change each thing

| To change | Where | What happens next |
|---|---|---|
| Blog, work, home page tagline and introduction, certifications, people I follow, photos | [Pages CMS](https://app.pagescms.org) | The site rebuilds and publishes itself |
| Career, map, education, languages, songs, form, colours and animations | `index.html` and `background.js` | Same, after `git push` |
| Fields and sections of the editor | `.pages.yml` and `tools/build.py` | Same, after `git push` |
| GitHub profile | [Morenovf/Morenovf](https://github.com/Morenovf/Morenovf) | A separate repository, updated on its own |

**Do not edit by hand**, because they are overwritten: `/en/`, `/it/`, `/blog/` and anything in `index.html` between marks such as `<!--P-->` and `<!--/P-->`.

## How it is published

```mermaid
flowchart LR
  A[Pages CMS] -->|save| C[content/ and photos/]
  B[Code] -->|push| D[index.html and tools/]
  C --> E[GitHub Actions]
  D --> E
  E -->|builds ES, EN, IT and blog| F[GitHub Pages]
```

It takes a couple of minutes. Pages CMS and GitHub Actions also commit to `main`, so run `git pull` before touching the code.

## What is in the repository

| Path | Purpose | Changed by |
|---|---|---|
| `content/`, `photos/` | Texts and photos | Pages CMS |
| `index.html`, `background.js`, `surf.mp3` | Design, neural network background and career track | Code |
| `tools/` | Builds and checks pages, monitors the site, adjusts photos and renders the track | Code |
| `.pages.yml` | Editor configuration | Code |
| `.github/` | Automation: publishing, monitoring and code analysis | Code |
| `en/`, `it/`, `blog/` | Generated pages | GitHub Actions |
| `robots.txt` | Keeps AI crawlers out, search engines in | Code |
| `versions.json` | Redesign history | `tools/build.py` |

Spanish is the main language of the site, so the source texts are in Spanish and the translations sit next to them.

## Security and monitoring

| Workflow | When | What it does |
|---|---|---|
| [Update website](.github/workflows/web.yml) | On every change | Builds, checks for leaked personal data and unsafe code, then publishes |
| [Monitor](.github/workflows/monitor.yml) | Every six hours | Checks availability, integrity, certificate and suppliers. Opens an issue if something fails |
| [Chaos monkey](.github/workflows/chaos.yml) | Weekly and on code changes | Attacks and breaks a disposable copy of the site to prove the defences work |
| [CodeQL](.github/workflows/codeql.yml) | On code changes and weekly | Static security analysis |

Controls, their ISO/IEC 27001:2022 reference and known limits: [SECURITY.md](SECURITY.md).

## Working on the code

Design tweak:

```bash
git pull
# edit index.html
git add -A && git commit -m "What changes" && git push
```

To preview it first: `python3 tools/build.py build`, `python3 tools/check.py` and `python3 -m http.server`.

Major redesign, which creates a new version and keeps the previous one in `/v1/`, `/v2/`...:

```bash
python3 tools/build.py new page.html "Title" "Change 1" "Change 2"
```

Each text can carry its translations: `"español|English|italiano"`. To go back to a previous version: `python3 tools/build.py restore 1`.

## External services

Form: Web3Forms. Visits: GoatCounter. Home page music: SoundCloud.

## Credits

- Home page songs: "Robotic" and "Raw Demo proyects", by F4brik!, from [SoundCloud](https://soundcloud.com/fabrik-tm).
- Career track: original composition made with public domain (CC0) recordings: guitars and bass by [Karoryfer Samples](https://github.com/sfzinstruments/karoryfer.black-and-green-guitars) and drums by [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums).
- Blog photos: author and licence in each caption.
- Typeface: [Outfit](https://github.com/google/fonts/tree/main/ofl/outfit), SIL Open Font License, in `fonts/`.
