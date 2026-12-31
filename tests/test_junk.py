"""junk.py: a wall of letters is made short, and everything people really write stays as it is."""
import standin
import base64, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import guards, junk, tongue

wall = base64.b64encode(bytes(range(256)) * 6).decode()
out = junk.shorter(wall); assert len(out) < 90 and str(len(wall)) in out and out.startswith("AAECAwQF")
assert junk.shorter(f"смотри {wall} вот") == f"смотри {out} вот"
out = junk.shorter("v " * 500 + "v"); assert out == "v v v… [и так 501 раз подряд]", out
assert junk.shorter("а" * 300).startswith("а" * 8 + "…") and not guards.reckons(junk.shorter("1+2/3x" * 60 + "Ab"), [])
for t in ("Привет! Как дела?", "сколько будет 2+2*3-4/5", "https://example.org/" + "a1" * 200, "ха ха ха ха ха", "ааааа!!!", "-- .-. / .... .-", "3" * 60, "Ну " + "очень " * 5 + "хочу", "def f(x):\n    return x + 1", ""): assert junk.shorter(t) == t, t
out = tongue.family("en").live.junk.shorter(wall); assert "in a row" in out, out
print("JUNK OK")
