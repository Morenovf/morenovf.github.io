"""Shrinks large pictures in photos/ and strips hidden data (location, camera, date)."""
import pathlib
from PIL import Image, ImageOps

for f in (pathlib.Path(__file__).resolve().parent.parent / "photos").iterdir():
    if f.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        continue
    with Image.open(f) as im:
        if max(im.size) <= 1600 and not im.getexif():
            continue
        profile = im.info.get("icc_profile")
        im = ImageOps.exif_transpose(im)
        im.thumbnail((1600, 1600))
        clean = Image.new(im.mode, im.size)
        clean.paste(im)
        if im.mode == "P":
            clean = im.convert("RGBA")
        clean.save(f, icc_profile=profile, **({"quality": 85, "optimize": True} if f.suffix.lower() != ".png" else {"optimize": True}))
        print("adjusted", f.name)
