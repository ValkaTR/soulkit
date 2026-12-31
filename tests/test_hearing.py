"""Checks that typed and spoken words are told apart: in her label, in the log and in her mind, and that recordings are kept privately. No model needed."""
import standin
import datetime, json, pathlib, shutil, sys, tempfile, types, wave
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, live, mind, recordings

home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
(home / "config.json").write_text(json.dumps({**json.loads((home / "config.json").read_text()), "log_messages": True, "log_secrets": True, "host_name": "ValkaTR"}))
I = mind.Soul("ollama", home); kot, asked = live.Who("Kot", "U-Kot"), []
def ollama(cfg, system, messages, exact=False, trace=None): asked.append((system, messages)); yield "Привет!"
mind.MINDS["ollama"] = ollama
L = live.Life.__new__(live.Life); L.isk = I; nothing = lambda *a, **k: None
L.turn_to = L.move = L.bubble = L.gesture = nothing; L.whisper = L.alone = lambda who: False; L.mouth, L.hushed, L.quiet = None, False, __import__("threading").RLock()
L.pages, L.box = types.SimpleNamespace(more=nothing, about=nothing, newest={}), types.SimpleNamespace(choose=lambda t: None, tunes={})
now = datetime.datetime(2026, 12, 27, 12, 0)
L.answer(now, kot, "привет"); L.answer(now, kot, "ну это эээ привет", voice={"recording": "a.flac", "speech": 1.2}); L.answer(now, kot, "пока")

labels = [m[-1]["content"].partition("] ")[0] for _, m in asked]
assert [("текстом" in l, "голосом" in l) for l in labels] == [(True, False), (False, True), (True, False)], labels
assert all(l.endswith('гость "Kot"') for l in labels), labels  # names stay last: the diary looks for them there
assert [mind.ALOUD in s for s, _ in asked] == [False, True, False]
assert "голосом" in asked[2][1][2]["content"]  # later she still knows how it was said
heard = [d for f in (home / "logs").glob("*.jsonl") for d in map(json.loads, f.read_text().splitlines()) if d["kind"] == "heard"]
assert [d["source"] for d in heard] == ["text", "voice", "text"] and heard[1]["voice"]["recording"] == "a.flac" and "voice" not in heard[0]

wav = home / "x.wav"
with wave.open(str(wav), "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000); f.writeframes(b"\1\0" * 4800)
R = recordings.Recordings(home); a, b = R.add(wav, "Kot", "U-Kot", False, {"text": "раз"}), R.add(wav, "ValkaTR", None, True, {"error": "x"})
assert a != b and (R.folder / a).stat().st_mode & 0o77 == 0 and R.index.stat().st_mode & 0o77 == 0 and R.folder.stat().st_mode & 0o77 == 0
R.forget(None); assert (R.folder / a).exists() and (R.folder / b).exists()  # nobody in particular
R.forget("U-Kot"); assert not (R.folder / a).exists() and (R.folder / b).exists()
R.forget(None, True); assert not (R.folder / b).exists() and R.index.read_text() == ""
shutil.rmtree(home); print("all good")
