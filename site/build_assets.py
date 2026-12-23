"""Makes the web fonts and pictures of the site.

    pip install pillow fonttools brotli
    python site/build_assets.py pictures
    python site/build_assets.py social
    python site/build_assets.py fonts <EBGaramond latin.woff2> <EBGaramond italic.woff2> <NotoSerifSC-VF.ttf> <EBGaramond-Regular.otf>

The Chinese font holds only the characters used on the pages. Run "fonts" again after a change of text;
tests/unit.test.js fails if a character is missing.
"""
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
RENDERS = SITE.parent / "models" / "renders"
# The box drawn round each flute, in mm: left and right of the ends, above and below the axis (see src/flute.js).
SIDE, ABOVE, BELOW = 9.5, 22, 40


def pictures():
    import numpy as np
    from PIL import Image

    def ramp(n, start, stop):
        return np.clip((np.arange(n) - start) / (stop - start), 0, 1)

    keys = json.loads((SITE / "data" / "dizi.json").read_text(encoding="utf-8"))["keys"]
    for k, d in keys.items():
        im = Image.open(RENDERS / f"dizi-{k}-hero.jpg").convert("RGB")
        s, axis = (2938 - 60) / d["length"], 259                         # the renders run from x = 60 to 2938, axis at y = 259
        a = np.asarray(im).astype(float)
        plain = 1 - np.clip((a.max(2) - a.min(2) - 6) / 14, 0, 1)        # grey pixels: below the tube that is the shadow
        below = ramp(len(a), axis + d["outer"] / 2 * s, axis + (d["outer"] / 2 + 1.6) * s)[:, None]
        light = 0.45 * plain * below + ramp(len(a), axis + (BELOW - 14) * s, axis + BELOW * s)[:, None]
        a += (255 - a) * np.clip(light, 0, 1)[..., None]                 # a lighter shadow that ends before the picture does
        im = Image.fromarray(a.round().astype("uint8"))
        box = (60 - SIDE * s, axis - ABOVE * s, 60 + (d["length"] + SIDE) * s, axis + BELOW * s)
        size = (round((d["length"] + 2 * SIDE) * 4), (ABOVE + BELOW) * 4)
        im.resize(size, Image.LANCZOS, box=box).save(SITE / "public" / "images" / f"dizi-{k}.webp", quality=84, method=6)
    for name, top, bottom, widths in (("dizi-D-close", 130, 860, (1000, 2400)), ("dizi-D-exploded", 130, 420, (1000, 2600))):
        a = np.asarray(Image.open(RENDERS / f"{name}.jpg").convert("RGB")).astype(float)[top:bottom]
        a += (255 - a) * ramp(len(a), len(a) * 0.72, len(a) - 1)[:, None, None] ** 1.5
        im = Image.fromarray(a.round().astype("uint8"))
        for w in widths:
            im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(SITE / "images" / f"{name}-{w}.webp", quality=82, method=6)
    left, right = im.crop((0, 0, 1408, im.height)), im.crop((1408, 0, 3000, im.height))      # two rows on a phone
    for half, cut in ((left, -1), (right, 0)):                                                # no hard edge in the shadow
        for x in range(40):
            at = half.width - 1 - x if cut else x
            strip = half.crop((at, 0, at + 1, half.height))
            half.paste(Image.blend(Image.new("RGB", strip.size, "white"), strip, x / 40), (at, 0))
    two = Image.new("RGB", (1592, 2 * im.height), "white")
    two.paste(left, (0, 0)), two.paste(right, (0, im.height))
    two = two.resize((1000, round(two.height * 1000 / two.width)), Image.LANCZOS)
    two.save(SITE / "images" / "dizi-D-exploded-phone.webp", quality=82, method=6)


def social():
    """The picture shown when the page is shared: 1280 x 640, all five flutes at one scale."""
    from io import BytesIO
    from fontTools.ttLib import TTFont
    from PIL import Image, ImageChops, ImageDraw, ImageFont

    font = TTFont(SITE / "fonts" / "eb-garamond.woff2")
    font.flavor = None
    ttf = BytesIO()
    font.save(ttf)

    def face(size):
        ttf.seek(0)
        return ImageFont.truetype(ttf, size)

    out, mm, left = Image.new("RGB", (1280, 640), "white"), 1120 / 680, 80
    for i, k in enumerate("CDEFG"):
        im = Image.open(SITE / "public" / "images" / f"dizi-{k}.webp").convert("RGB")
        im = im.resize((round(im.width / 4 * mm), round(im.height / 4 * mm)), Image.LANCZOS)
        layer = Image.new("RGB", out.size, "white")
        layer.paste(im, (round(left - SIDE * mm), 218 + i * 78))
        out = ImageChops.multiply(out, layer)
    d = ImageDraw.Draw(out)
    d.text((left - 5, 168), "Dizi", font=face(132), fill="#141210", anchor="ls")
    d.text((1200, 168), "Chinese bamboo flutes in five keys", font=face(38), fill="#141210", anchor="rs")
    out.save(SITE / "public" / "social.jpg", quality=90, optimize=True)


def han(*files):
    text = "".join((SITE / f).read_text(encoding="utf-8") for f in files)
    return "".join(sorted(set(re.findall(r"[\u2e80-\u9fff\uff00-\uffef\u3000-\u303f\u266f]", text))))


def fonts(roman, italic, noto, greek):
    from fontTools.subset import Options, Subsetter
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    def make(source, target, text=None):
        f = TTFont(source)
        if "fvar" in f:
            f = instantiateVariableFont(f, {"wght": 400})
        o = Options()
        o.layout_features = ["kern", "liga", "lnum", "onum", "tnum", "pnum", "ccmp", "mark", "locl", "calt"]
        o.name_IDs, o.flavor = [0, 1, 2, 5, 13, 14], "woff2"
        s = Subsetter(o)
        s.populate(unicodes=[ord(c) for c in text] if text else list(f.getBestCmap()))
        s.subset(f)
        for sign in () if "glyf" not in f else filter(None, (f.getBestCmap().get(c) for c in (0x266d, 0x266f))):   # signs as narrow as Latin letters
            g, side = f["glyf"][sign], 40
            f["glyf"][sign].coordinates.translate((side - g.xMin, 0)) if hasattr(g, "coordinates") else None
            g.recalcBounds(f["glyf"])
            f["hmtx"][sign] = (g.xMax + side, side)
        f.flavor = "woff2"
        f.save(SITE / "fonts" / target)

    make(roman, "eb-garamond.woff2")
    make(italic, "eb-garamond-italic.woff2")
    make(greek, "eb-garamond-greek.woff2", "ΓΔλ")
    text = dict(en=han("index.html"), zh=han("zh/index.html", "src/text.js"))
    for page, characters in text.items():
        make(noto, f"noto-serif-sc-{page}.woff2", characters + "\u266d\u266f")
    (SITE / "fonts" / "characters.json").write_text(json.dumps(text, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    {"pictures": pictures, "social": social, "fonts": fonts}[sys.argv[1]](*sys.argv[2:])
