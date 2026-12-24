# morenovf.github.io

Web personal de Morenovf en español, inglés e italiano: https://morenovf.github.io

## Dónde se cambia cada cosa

| Quiero cambiar | Dónde | Qué pasa después |
|---|---|---|
| Blog, trabajos, frase y presentación de portada, certificaciones, gente que sigo, fotos | [Pages CMS](https://app.pagescms.org) | La web se rehace y se publica sola |
| Trayectoria, mapa, estudios, idiomas, canciones, formulario, colores y animaciones | `index.html` y `fondo.js` | Al hacer `push`, igual |
| Campos y secciones del editor | `.pages.yml` y `herramientas/version.py` | Al hacer `push`, igual |
| Perfil de GitHub | [Morenovf/Morenovf](https://github.com/Morenovf/Morenovf) | Es otro repositorio: se cambia aparte |

**No se editan a mano**, porque se sobrescriben: `/en/`, `/it/`, `/blog/` y lo que hay en `index.html` entre marcas como `<!--P-->` y `<!--/P-->`.

## Cómo se publica

```mermaid
flowchart LR
  A[Pages CMS] -->|guardar| C[contenido/ y fotos/]
  B[Código] -->|push| D[index.html y herramientas/]
  C --> E[GitHub Actions]
  D --> E
  E -->|genera ES, EN, IT y blog| F[GitHub Pages]
```

Tarda un par de minutos. Pages CMS y GitHub Actions también hacen commits en `main`: antes de tocar el código, `git pull`.

## Qué hay en el repositorio

| Ruta | Para qué | Quién la cambia |
|---|---|---|
| `contenido/`, `fotos/` | Textos y fotos | Pages CMS |
| `index.html`, `fondo.js`, `surf.mp3` | Diseño, fondo de red neuronal y tema de la trayectoria | Código |
| `herramientas/` | Genera páginas, ajusta fotos y monta el tema | Código |
| `.pages.yml` | Configuración del editor | Código |
| `.github/workflows/web.yml` | Automatización | Código |
| `en/`, `it/`, `blog/` | Páginas generadas | GitHub Actions |
| `versiones.json` | Historial de rediseños | `herramientas/version.py` |

## Tareas de código

Retoque de diseño:

```bash
git pull
# editar index.html
git add -A && git commit -m "Qué cambia" && git push
```

Para verlo antes de publicar: `python3 herramientas/version.py idiomas` y `python3 -m http.server`.

Rediseño grande, que crea una versión nueva y guarda la anterior en `/v1/`, `/v2/`...:

```bash
python3 herramientas/version.py nueva pagina.html "Título" "Cambio 1" "Cambio 2"
```

Cada texto puede llevar sus traducciones: `"español|English|italiano"`. Para volver a una versión anterior: `python3 herramientas/version.py restaurar 1`.

## Servicios externos

Formulario: Web3Forms. Visitas: GoatCounter. Música de portada: SoundCloud.

## Créditos

- Temas de portada: "Robotic" y "Raw Demo proyects", de F4brik!, desde [SoundCloud](https://soundcloud.com/fabrik-tm).
- Tema de la trayectoria: composición original con grabaciones en dominio público (CC0): guitarras y bajo de [Karoryfer Samples](https://github.com/sfzinstruments/karoryfer.black-and-green-guitars) y batería [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums).
- Fotos del blog: autor y licencia en el pie de cada imagen.
