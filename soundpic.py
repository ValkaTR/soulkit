"""A picture, or a few words, as plain bytes for synth.py. Run by soundlab.py with voice/.venv, which has Pillow:
  python soundpic.py colour FILE WIDTH HEIGHT        red, green, blue of each pixel; the whole picture, with black beside it
  python soundpic.py grey FILE HEIGHT WIDEST         first its width in two bytes, then how bright each pixel is
  python soundpic.py words TEXT HEIGHT WIDEST        the same, the words in white"""
import pathlib, sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = pathlib.Path(__file__).resolve().parent / "fonts/DejaVuSansMono-Bold.ttf"


def main(what, source, a, b):
    a, b = int(a), int(b)
    if what == "words":
        font = ImageFont.truetype(str(FONT), a * 2)
        l, t, r, u = font.getbbox(source)
        im = Image.new("L", (r - l, u - t))
        ImageDraw.Draw(im).text((-l, -t), source, 255, font)
    else:
        with Image.open(source) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
    if what == "colour":
        return ImageOps.pad(im, (a, b), Image.LANCZOS, color=(0, 0, 0)).tobytes()
    wide = max(1, min(b, round(im.width * a / im.height)))
    im = im.convert("L")
    if what == "grey":
        im = ImageOps.autocontrast(im, cutoff=1)
    return wide.to_bytes(2, "big") + im.resize((wide, a), Image.LANCZOS).tobytes()


if __name__ == "__main__":
    sys.stdout.buffer.write(main(*sys.argv[1:]))
