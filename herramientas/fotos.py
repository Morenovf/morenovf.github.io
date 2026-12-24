"""Encoge las fotos grandes de fotos/ y les quita los datos ocultos (lugar, cámara, fecha)."""
import pathlib
from PIL import Image, ImageOps

for f in (pathlib.Path(__file__).resolve().parent.parent / "fotos").iterdir():
    if f.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        continue
    with Image.open(f) as im:
        if max(im.size) <= 1600 and not im.getexif():
            continue
        color = im.info.get("icc_profile")
        im = ImageOps.exif_transpose(im)
        im.thumbnail((1600, 1600))
        limpia = Image.new(im.mode, im.size)
        limpia.paste(im)
        if im.mode == "P":
            limpia = im.convert("RGBA")
        limpia.save(f, icc_profile=color, **({"quality": 85, "optimize": True} if f.suffix.lower() != ".png" else {"optimize": True}))
        print("ajustada", f.name)
