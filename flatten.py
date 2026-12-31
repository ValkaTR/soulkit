"""A picture somebody put on the plate -> a JPEG for her eyes and her album. Run by plate.py with voice/.venv, which has Pillow:  python flatten.py IN OUT
With "full" after them it stays as large as it is, for hanging it in the world, see showing.py. Otherwise it prints a print of the picture, by which the same one is known again, see memes.py.

No bigger than she can take in (about a megapixel), never cropped, the first frame of a moving one, without any hidden notes of the original file.
Transparent places become light or dark, whichever lets the picture stand out."""
import sys
from PIL import Image, ImageOps, ImageStat

PIXELS, LONGEST, SHORTEST = 1_050_000, 2000, 64
LARGE = 4096  # no side is longer than this, not even in full
KINDS = ("PNG", "JPEG", "WEBP", "GIF", "BMP", "TGA", "TIFF")


def flatten(source, to, full=False):
    with Image.open(source, formats=KINDS) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((LARGE, LARGE))
        im = im.convert("RGBA")
    clear = im.getchannel("A")
    seen = ImageStat.Stat(im.convert("L"), clear.point(lambda a: 255 if a > 40 else 0))
    if not seen.count[0]:
        raise ValueError("nothing to see: it is all transparent")
    under = Image.new("RGBA", im.size, (40, 40, 48, 255) if seen.mean[0] > 150 else (245, 245, 245, 255))
    im = Image.alpha_composite(under, im).convert("RGB")
    k = min(1, (PIXELS / (im.width * im.height)) ** .5, LONGEST / max(im.size))
    if k < 1 and not full:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    if min(im.size) < SHORTEST:  # too thin or tiny for her eyes: a border, or larger
        n = SHORTEST // max(im.size) + 1
        im = im.resize((im.width * n, im.height * n), Image.NEAREST) if n > 1 else im
        im = ImageOps.pad(im, (max(im.width, SHORTEST), max(im.height, SHORTEST)), color=(128, 128, 128)) if min(im.size) < SHORTEST else im
    im.save(to, "JPEG", quality=95 if full else 90)


def fingerprint(file):
    """256 bits in hex, 16 rows of 16: whether each spot is brighter than the one to its right. Nearly the same for a smaller, paler or worse copy."""
    with Image.open(file) as im:
        im = im.convert("L").resize((17, 16), Image.LANCZOS)
    p = im.tobytes()
    return f"{int(''.join('1' if p[17 * y + x] > p[17 * y + x + 1] + 2 else '0' for y in range(16) for x in range(16)), 2):064x}"


if __name__ == "__main__":
    flatten(*sys.argv[1:3], full=sys.argv[3:] == ["full"])
    if sys.argv[3:] != ["full"]:
        print(fingerprint(sys.argv[2]))
