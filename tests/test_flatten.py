"""Checks that any picture becomes one her eyes can take. Needs Pillow: run it with voice/.venv/bin/python. No model."""
import standin
import pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import Image
import flatten

d = pathlib.Path(tempfile.mkdtemp())
def do(im, ending="png", **k):
    im.save(d / f"in.{ending}", **k); flatten.flatten(d / f"in.{ending}", d / "out.jpg"); out = Image.open(d / "out.jpg"); assert out.format == "JPEG" and out.mode == "RGB" and min(out.size) >= 64 and out.width * out.height < 1_100_000; return out
assert do(Image.new("RGB", (640, 480), "red")).size == (640, 480)
big = do(Image.new("RGB", (6000, 3000), "red")); assert abs(big.width / big.height - 2) < .01
do(Image.new("RGB", (3000, 8), "red")); do(Image.new("RGB", (1, 1), "red")); do(Image.new("P", (90, 90))); do(Image.new("L", (90, 90)), "webp"); do(Image.new("I;16", (90, 90)))
ink = lambda c: Image.composite(Image.new("RGBA", (90, 90), c), Image.new("RGBA", (90, 90), (0, 0, 0, 0)), Image.new("L", (90, 90)).point(lambda v: 0) if c is None else Image.linear_gradient("L").resize((90, 90)).point(lambda v: 255 if v > 128 else 0))
for c, dark in (("white", True), ("black", False)): assert (do(ink(c)).getpixel((5, 5))[0] < 100) == dark  # transparent: the writing stands out
g = do(Image.new("RGB", (80, 80), "blue"), "gif", save_all=True, append_images=[Image.new("RGB", (80, 80), "red")]); assert g.getpixel((40, 40))[2] > 200  # the first frame
turned = Image.new("RGB", (200, 100)); x = turned.getexif(); x[274] = 6; assert do(turned, "jpg", exif=x).size == (100, 200) and not Image.open(d / "out.jpg").getexif()
for bad in (b"", b"hello", b"%!PS-Adobe-3.0 EPSF-3.0\n"):
    (d / "bad").write_bytes(bad)
    try: flatten.flatten(d / "bad", d / "no.jpg"); raise SystemExit("a bad file was taken")
    except OSError: assert not (d / "no.jpg").exists()
try: do(Image.new("RGBA", (90, 90), (0, 0, 0, 0))); raise SystemExit("nothing to see")
except ValueError: pass
# in full, for hanging it in the world: its own size, and still without hidden notes
im = Image.effect_noise((3000, 2000), 60).convert("RGB"); x = im.getexif(); x[271] = "secret camera"; im.save(d / "large.jpg", exif=x)
import subprocess; subprocess.run([sys.executable, "flatten.py", d / "large.jpg", d / "full.jpg", "full"], check=True, cwd=pathlib.Path(flatten.__file__).parent)
out = Image.open(d / "full.jpg"); assert out.size == (3000, 2000) and not out.getexif()
Image.new("RGB", (6000, 3000), "red").save(d / "huge.png"); flatten.flatten(d / "huge.png", d / "full.jpg", full=True); assert Image.open(d / "full.jpg").size == (4096, 2048)
print("FLATTEN OK")
