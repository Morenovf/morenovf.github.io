# morenovf.github.io

Web personal de Morenovf: https://morenovf.github.io

- `index.html`: versión publicada, en español. `/en/` y `/it/` se generan a partir de ella.
- `blog.json`: entradas del blog. `/blog/` se genera a partir de él.
- `fondo.js`: fondo de red neuronal.
- `surf.mp3`: tema de la trayectoria.
- `versiones.json`: historial. Solo se crea una versión nueva cuando hay un rediseño grande; la anterior se guarda en `/v1/`, `/v2/`...

## Publicar una versión nueva (solo rediseños grandes)

```bash
python3 herramientas/version.py nueva pagina.html "Título" "Cambio 1" "Cambio 2"
git add -A && git commit -m "v2: Título" && git push
```

Cada texto puede llevar sus traducciones: `"español|English|italiano"`.

## Volver a una versión anterior

```bash
python3 herramientas/version.py restaurar 1
```

Para un retoque pequeño sin crear versión, edita `index.html` y ejecuta `python3 herramientas/version.py idiomas`.

## Créditos

- Temas de portada: "Robotic" y "Raw Demo proyects", de F4brik!, desde [SoundCloud](https://soundcloud.com/fabrik-tm).
- Tema de la trayectoria: composición original con grabaciones en dominio público (CC0): guitarras y bajo de [Karoryfer Samples](https://github.com/sfzinstruments/karoryfer.black-and-green-guitars) y batería [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums).
- Fotos del blog: autor y licencia en el pie de cada imagen.
