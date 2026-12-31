"""Checks tools/setup.py on a made-up copy of the project: names, settings for each mind, the mod loader, the launch options, and that setup.sh leaves the wrong folders alone. Nothing is downloaded or installed."""
import standin
import hashlib, io, json, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import setup as s

box = pathlib.Path(tempfile.mkdtemp())
release = ROOT / "release/files" if (ROOT / "release/files").exists() else ROOT
for id in ("shoroh_ru", "shoroh_en"):
    (box / "characters" / id).mkdir(parents=True)
    for f in ("soul.md", "character.json"): shutil.copy(release / "characters" / id / f, box / "characters" / id)
(box / "own_account").mkdir(); shutil.copy(release / "own_account/config.example.json", box / "own_account"); s.ROOT, was = box, s.ROOT
ru, en = box / "characters/shoroh_ru", box / "characters/shoroh_en"
made = (ru / "character.json").read_text(), (ru / "soul.md").read_text(); (ru / "config.json").unlink(missing_ok=True)
s.rename(ru, "Уголёк", "Ugolek", s.names.cases("Уголёк", True)); d = json.loads((ru / "config.json").read_text())["renamed"]; assert d["cases"][4] == "Угольком" and d["at"] == "" and not d["was"] and s.known(ru)["name"] == "Уголёк" and s.known(ru)["full_name"] == "UgolekAI"
assert made == ((ru / "character.json").read_text(), (ru / "soul.md").read_text())  # these stay as they came
(ru / "state.json").write_text("{}"); s.rename(ru, "Тучка", "Tuchka", s.names.cases("Тучка", False)); assert json.loads((ru / "config.json").read_text())["renamed"]["was"] == ["Уголёк", "Ugolek"]; (ru / "state.json").unlink()
s.settle(ru, "small", True); assert s.known(ru)["name"] == "Тучка"

file = ru / "config.json"; file.unlink(missing_ok=True); assert s.settled(ru) == (None, True)
s.settle(ru, "small", True); c = json.loads(file.read_text()); assert c["ollama"]["model"] == "soulkit-small" and c["hearing_on"] == "cpu" and "body" not in c and "autostart" not in c and s.settled(ru) == ("small", True)
file.write_text(json.dumps({**c, "turns": 30, "sulk_chance": 0.1})); s.settle(ru, "small", True); assert json.loads(file.read_text())["turns"] == 30  # set by hand: it stays
s.settle(ru, "large", False); c = json.loads(file.read_text()); assert c == {"turns": 30, "sulk_chance": 0.1, "own_mind": "", "voice": False, "hearing": False} and s.settled(ru) == ("large", False), c
s.settle(ru, "qwen4", True); assert s.settled(ru) == ("qwen4", True)
file.write_text('{"body": "user", "resonite": {"service": "x"}}'); s.settle(ru, "large", True); assert json.loads(file.read_text())["body"] == "user" and json.loads(file.read_text())["resonite"]["service"] == "x"

# the launch options: only those of Resonite
v = box / "steam/userdata/1/config"; v.mkdir(parents=True)
block = lambda app, o: f'\t\t"{app}"\n\t\t{{\n\t\t\t"cloud"\n\t\t\t{{\n\t\t\t}}\n\t\t\t"LaunchOptions"\t\t"{o}"\n\t\t}}\n'
(v / "localconfig.vdf").write_text(block("1", "other") + block(s.APP, "A=1 %command% -LoadAssembly Libraries/ResoniteModLoader.dll") + block("3", "another"))
assert s.options([box / "steam"]) == ["A=1 %command% -LoadAssembly Libraries/ResoniteModLoader.dll"] and s.options([box / "nothing"]) == []

# the mod loader: brought if missing, thrown away if it is another file, left alone if it is there
r = box / "Resonite"; r.mkdir(); s.urllib.request.urlopen = lambda *a, **k: io.BytesIO(b"dll"); files = dict(s.LOADER_FILES)
try: s.loader(r)
except SystemExit: assert not [f for f in r.rglob("*") if f.is_file()]
else: raise SystemError("a wrong file was taken")
s.LOADER_FILES = {f: hashlib.sha256(b"dll").hexdigest() for f in files}; assert s.loader(r) and all((r / f).read_bytes() == b"dll" for f in files)
(r / "Libraries/ResoniteModLoader.dll").write_bytes(b"newer"); assert not s.loader(r) and (r / "Libraries/ResoniteModLoader.dll").read_bytes() == b"newer"
s.runs = lambda: True; s.mods(r, yes=True); assert not (r / "rml_mods").exists()  # never while Resonite runs

(box / "need.txt").write_text("numpy\nno-such-thing==1\n"); (box / ".venv/bin").mkdir(parents=True); (box / ".venv/bin/python").symlink_to(sys.executable)
assert "no-such-thing==1" in s.lacking(box, box / "need.txt") and s.lacking(box / "own_account", box / "need.txt") == ["Python"]

# the shell part: not in the template, not where there are other characters; no word it does not know
(box / "tools").mkdir(); shutil.copy(was / "setup.sh", box); shutil.copy(was / "tools/download.sh", box / "tools")
sh = lambda *a: (lambda p: (p.returncode, p.stdout + p.stderr))(subprocess.run(["bash", box / "setup.sh", *a], capture_output=True, text=True))
assert sh("--nonsense")[0] == 1 and "--check" in sh("--help")[1]
(box / ".made_by_release").touch(); assert "template" in sh()[1]; (box / ".made_by_release").unlink(); shutil.rmtree(box / "own_account"); code, said = sh(); assert code and "not a copy" in said
assert not list(box.glob(".tools*"))
shutil.rmtree(box)
print("SETUP OK")
