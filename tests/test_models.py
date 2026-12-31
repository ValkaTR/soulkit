"""Which models there are, how one is chosen, other eyes for a blind mind, and changing while she is awake. No model needed."""
import standin
import contextlib, http.server, io, json, pathlib, struct, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, live, mind, models, papers
quiet = lambda: contextlib.redirect_stdout(io.StringIO())

tmp = pathlib.Path(tempfile.mkdtemp()); models.MINDS, models.VOICES, models.HEARINGS, models.QWEN4 = tmp / "minds", tmp / "voices", tmp / "hearings", tmp / "qwen4"
for d in (models.MINDS / "Big", models.VOICES / "0.6B-Base/speech_tokenizer", models.VOICES / "2B-Base/speech_tokenizer", models.VOICES / "Design", models.VOICES / ".new.part", models.QWEN4 / "model"): d.mkdir(parents=True)
def gguf(file, **notes):
    t = lambda s: struct.pack("<Q", len(s.encode())) + s.encode()
    file.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, len(notes)) + b"".join(t(k.replace("__", ".")) + (struct.pack("<I", 8) + t(v) if isinstance(v, str) else struct.pack("<II", 4, v)) for k, v in notes.items()))

# the files: a loose one, a folder with eyes, one that is not all here yet; something that is no model
assert models.files() == {}
gguf(models.MINDS / "Small.gguf", general__architecture="z", z__context_length=4096, tokenizer__chat_template="{{ messages }}"); (models.MINDS / "README.md").touch()
gguf(models.MINDS / "Big/Big-Q4-00001-of-00002.gguf", general__architecture="z", z__context_length=99999, z__expert_count=8, tokenizer__chat_template="tools reasoning"); (models.MINDS / "Big/mmproj-F16.gguf").touch(); (models.MINDS / "Big/ru-lora.gguf").touch()
assert list(models.files()) == ["Small"]; (models.MINDS / "Big/Big-Q4-00002-of-00002.gguf").write_bytes(b"x" * 9)
f = models.files(); assert list(f) == ["Small", "Big"] and f["Big"]["eyes"].name == "mmproj-F16.gguf" and [x.name for x in f["Big"]["over"]] == ["ru-lora.gguf"] and f["Big"]["size"] > 9
assert models.able(f["Big"]) == (["completion", "vision", "tools", "thinking"], 99999, True) and models.able(f["Small"]) == (["completion"], 4096, False)
(models.MINDS / "Broken.gguf").write_bytes(b"no"); assert models.able(models.files()["Broken"])[0] == ["completion"]; (models.MINDS / "Broken.gguf").unlink()

# the voices: only those that can speak with a given voice, and only when all of them is there
for n, kind, big in (("0.6B-Base", "base", 10), ("2B-Base", "base", 3 * 2 ** 20), ("Design", "voice_design", 5), (".new.part", "base", 5)):
    (models.VOICES / n / "config.json").write_text(json.dumps({"tts_model_type": kind})); (models.VOICES / n / "model.safetensors").write_bytes(b"x" * big)
(models.VOICES / "0.6B-Base/speech_tokenizer/model.safetensors").touch(); assert list(models.voices()) == ["0.6B-Base"]
(models.VOICES / "2B-Base/speech_tokenizer/model.safetensors").touch(); assert list(models.voices()) == ["0.6B-Base", "2B-Base"] and models.more_room("2B-Base") == 2 and models.more_room("") == 0

# the ears: two kinds, wherever they lie, and only when all of it is there
def ears(folder, kind, big, *more):
    folder.mkdir(parents=True); (folder / "config.json").write_text(json.dumps({"architectures": [kind]})); (folder / "model.safetensors").write_bytes(b"x" * big)
    for f in more: (folder / f).touch()
assert models.hearings() == {} and models.ears("") == (None, 0)
ears(models.VOICES / "turbo", "WhisperForConditionalGeneration", 5 * 2 ** 20, "preprocessor_config.json"); assert models.ears("") == (models.VOICES / "turbo", 5), "any is better than none"
ears(models.HEARINGS / models.EARS, "GigaAMModel", 2 ** 20); ears(models.HEARINGS / "half", "WhisperForConditionalGeneration", 5); ears(models.HEARINGS / "other", "LlamaForCausalLM", 5)
ears(models.HEARINGS / "large", "WhisperForConditionalGeneration", 5, "preprocessor_config.json"); (models.HEARINGS / "large/model.safetensors.index.json").write_text(json.dumps({"weight_map": {"a": "model-1.safetensors"}}))
assert list(models.hearings()) == [models.EARS, "turbo"] and models.ears("turbo") == (models.VOICES / "turbo", 4) and models.ears("") == models.ears("gone") == (models.HEARINGS / models.EARS, 0)
(models.HEARINGS / "large/model-1.safetensors").touch(); assert "large" in models.hearings()
assert list(models.voices()) == ["0.6B-Base", "2B-Base"]

# a played Ollama
CAN = {"usual": ["completion", "vision", "tools", "thinking"], "blind": ["completion"], "embed": ["embedding"], "stubborn": ["completion", "vision", "thinking"], "heavy": ["completion", "tools", "thinking"]}
got, fails = [], set()
class Ollama(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def give(self, d, code=200):
        self.send_response(code); self.end_headers(); self.wfile.write(json.dumps(d).encode() + b"\n")
    def do_GET(self):
        self.give({"/api/version": {"version": "1"}, "/api/tags": {"models": [{"name": n + ":latest", "size": 2 ** 30} for n in CAN]}}[self.path])
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); n = b["model"].removesuffix(":latest")
        if self.path == "/api/show": return self.give({"capabilities": CAN[n], "model_info": {"z.context_length": 2048 if n == "blind" else 99999}})
        got.append((self.path, b))
        if n in fails: return self.give({"error": "out of memory"}, 500)
        if n == "stubborn" and isinstance(b.get("think"), str): return self.give({"error": f"think value \"{b['think']}\" is not supported"}, 400)
        self.give({"message": {"content": "рыжий кот на крыше" if (b.get("messages") or [{}])[-1].get("images") else "ага"}, "done": True, "done_reason": "stop"})
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Ollama); threading.Thread(target=s.serve_forever, daemon=True).start(); host = f"http://127.0.0.1:{s.server_port}"
home = tmp / "home"; home.mkdir(); (home / "soul.md").write_text("Ты Душа.")
OWN = {"mind": "ollama", "voice": True, "log_messages": False, "own_minds": {"door": {"host": host, "model": "door", "called": "Дверь"}}, "ollama": {"host": host, "model": "usual", "called": "Обычный", "num_ctx": 24576, "think": "low"}}
(home / "config.json").write_text(json.dumps(OWN)); cfg = lambda: character.settings(home); ids = lambda kind: [x["id"] for x in models.choices(cfg(), kind)]
assert ids("mind") == ["", "ollama:blind", "ollama:heavy", "ollama:stubborn", "file:Small", "file:Big", "none"] and ids("eyes") == ["", "ollama:usual", "ollama:stubborn", "file:Big", "none"] and ids("voice") == ["", "2B-Base", "none"] and ids("hearing") == ["", "large", "turbo", "none"], (ids("mind"), ids("eyes"))
gguf(models.MINDS / "Fresh.gguf", general__architecture="z"); assert "file:Fresh" in ids("mind"); (models.MINDS / "Fresh.gguf").unlink(); assert "file:Fresh" not in ids("mind")  # there as soon as its file is
assert "● 1. Обычный" in models.listed(cfg()) and "blind (Ollama, 1,0 ГБ, без глаз и инструментов)" in models.listed(cfg())
assert models.find(cfg(), "mind", "2")["id"] == "ollama:blind" and models.find(cfg(), "mind", "big")["id"] == "file:Big" and models.find(cfg(), "mind", "обычный")["id"] == ""
for bad in ("9", "0", "b", "нет такой", ""):
    try: models.find(cfg(), "mind", bad); raise SystemError(bad)
    except ValueError: pass

# what a choice does to the settings; the rest stays as it was
models.save(home, "mind", "file:Big"); c = cfg()["ollama"]; assert c["model"] == "Big" and c["host"] == models.DOOR and c["service"] and c["think"] == "low" and cfg()["ollama_usual"]["model"] == "usual"
models.save(home, "mind", "door"); assert cfg()["ollama"]["called"] == "Дверь"; models.save(home, "mind", "ollama:gone"); assert ids("mind")[-1] == "ollama:gone" and "сейчас этой модели нет" in models.listed(cfg())
models.save(home, "mind", ""); models.save(home, "eyes", "ollama:usual"); assert "eyes" not in cfg()["ollama"]  # the mind itself is no go-between
assert {k: v for k, v in json.loads((home / "config.json").read_text()).items() if k not in ("own_mind", "eyes_model")} == OWN

# a mind that cannot see, think or use tools is not asked to; other eyes tell it what is in a picture, once
def say(messages=({"role": "user", "content": "кто это?", "images": ["QUJD"]},), **more):
    got.clear()
    with quiet(): out = "".join(mind.ask_ollama({**cfg()["ollama"], "tools": [("t", "", {})], **more}, "S", list(messages)))
    return out, [b for p, b in got]
assert say()[1][0]["messages"][-1]["images"] and len(got) == 1 and got[0][1]["tools"] and got[0][1]["think"] == "low"
models.save(home, "mind", "ollama:blind"); models.save(home, "eyes", ""); _, b = say(); assert "нет глаз" in b[0]["messages"][-1]["content"] and "images" not in b[0]["messages"][-1] and "tools" not in b[0] and b[0]["think"] is False
models.save(home, "eyes", "ollama:usual"); _, b = say(); assert [x["model"] for x in b] == ["usual", "blind"] and "кто это?" in b[0]["messages"][0]["content"] and "рыжий кот" in b[1]["messages"][-1]["content"]
assert len(say()[1]) == 1  # she remembers what they saw
fails.add("usual"); _, b = say([{"role": "user", "content": "а тут?", "images": ["QQ"]}]); assert "не разглядела" in b[-1]["messages"][-1]["content"]; fails.clear()
models.save(home, "mind", "ollama:stubborn"); models.save(home, "eyes", ""); o, b = say(); assert o == "рыжий кот на крыше" and [x["think"] for x in b] == ["low", True] and [x["think"] for x in say()[1]] == [True]
models.save(home, "mind", "")

# awake: from one model to another and, if it fails, back
class Mouth:
    dead = False
    def __init__(self, good): self.up, self.dead = threading.Event(), not good; self.up.set()
    def finish(self, *a, **k): pass
    def close(self): log.append("quiet")
log, shown, good_voice = [], [], [True]
L = live.Life.__new__(live.Life); L.flesh = types.SimpleNamespace(home=home, voice=home / "soul.md", voice_text="x"); L.isk = mind.Soul("ollama", home); L.selves = {"ru": L.isk}; L.mouth = Mouth(True)
L.bubble = lambda t, **k: shown.append(t); L.know = lambda: None; L.pages = types.SimpleNamespace(newest=None); L.answering = False
def start_voice(): L.mouth = Mouth(good_voice[0] or not cfg()["voice_model"]); log.append(cfg()["voice_model"])
L.start_voice = start_voice
with quiet():
    got.clear(); assert "теперь blind" in L.choose_model("mind", "ollama:blind") and L.isk.cfg["ollama"]["model"] == "blind" and L.isk.cfg["ollama"]["num_ctx"] == 2048 and [(p, b["model"]) for p, b in got] == [("/api/generate", "usual"), ("/api/chat", "blind")]
    assert "и так" in L.choose_model("mind", "ollama:blind") and "больше нет" in L.choose_model("mind", "ollama:nobody")
    fails.add("heavy"); assert "Остаюсь на прежней" in L.choose_model("mind", "ollama:heavy") and L.isk.cfg["ollama"]["model"] == "blind" and cfg()["own_mind"] == "ollama:blind" and got[-1][1]["model"] == "blind"; fails.clear()
    assert "vision" not in L.isk.senses() and "теперь usual" in L.choose_model("eyes", "ollama:usual") and "vision" in L.isk.senses() and "смотрит модель usual" in L.isk.seers()
    assert "теперь 2B" in L.choose_model("voice", "2B-Base") and log == ["quiet", "2B-Base"]
    log.clear(); L.choose_model("voice", ""); good_voice[0] = False; assert "Остаюсь" in L.choose_model("voice", "2B-Base") and cfg()["voice_model"] == "" and log[-1] == "" and not L.mouth.dead
    # her hearing: without the button only the choice is kept; with it the program begins again, and she keeps the old one if it cannot
    L.ids, L.ears = {}, None; assert "теперь turbo" in L.choose_model("hearing", "turbo") and cfg()["hearing_model"] == "turbo"; L.choose_model("hearing", "")
    def anew(room):
        log.append(cfg()["hearing_model"])
        if cfg()["hearing_model"] == "large": raise RuntimeError("no")
    L.ids, L.can_hear, L.ears, L.room_to_hear = {f"k{live.TALK}_t": "t"}, lambda: True, types.SimpleNamespace(closed=False, hearing=types.SimpleNamespace(anew=anew)), None; log.clear()
    assert "теперь turbo" in L.choose_model("hearing", "turbo") and "Остаюсь на прежней" in L.choose_model("hearing", "large") and cfg()["hearing_model"] == "turbo" and log == ["turbo", "large", "turbo"]
    assert "и так" in L.choose_model("hearing", "turbo"); L.ears.closed = True  # deaf: chosen once more, she tries again
    def start_ears(): L.ears = types.SimpleNamespace(closed=False, hearing=types.SimpleNamespace(anew=anew)); t = threading.Thread(target=log.append, args=("awake",)); t.start(); return t
    L.start_ears = start_ears; assert "теперь turbo" in L.choose_model("hearing", "turbo") and log[-1] == "awake"; L.choose_model("hearing", "")

# without any: she says so honestly, asks nobody, and everything comes back
assert all(models.find(cfg(), k, w)["id"] == "none" for k in models.KINDS for w in ("нет", "none", "выкл"))
models.save(home, "eyes", "none"); _, b = say(); assert len(b) == 1 and "выключены" in b[0]["messages"][-1]["content"] and "images" not in b[0]["messages"][-1]
with quiet(): L.isk.refit()
assert "vision" not in L.isk.senses() and "выключены" in L.isk.seers(); models.save(home, "eyes", "")
with quiet():
    L.isk.refit(); was = L.isk.cfg["ollama"]["model"]; got.clear(); assert "теперь нет" in L.choose_model("mind", "none") and L.isk.off() and [(p, b["model"]) for p, b in got] == [("/api/generate", was)], got
    got.clear()
    try: "".join(mind.ask_ollama(L.isk.cfg["ollama"], "S", [])); raise SystemError
    except mind.Off as e: assert "F4" in str(e) and not got
    assert L.think(lambda: False) is False
    assert "и так" in L.choose_model("mind", "none") and "теперь Обычный" in L.choose_model("mind", "") and not L.isk.off() and got[-1][1]["model"] == "usual"
    good_voice[0] = True; L.start_voice = types.MethodType(live.Life.start_voice, L); assert "теперь нет" in L.choose_model("voice", "none") and L.mouth is None and "и так" in L.choose_model("voice", "none")
    L.start_voice = start_voice; assert "теперь 0.6B" in L.choose_model("voice", "") and L.mouth
    done = []; L.ears = types.SimpleNamespace(closed=False, close=lambda: done.append("closed"), deaf=lambda: done.append("grey")); assert "теперь нет" in L.choose_model("hearing", "none") and done == ["closed", "grey"]; L.ears.closed = True
    assert "и так" in L.choose_model("hearing", "none") and "теперь" in L.choose_model("hearing", "") and log[-1] == "awake"

# F4: the same lists; Enter chooses
jobs, chosen = [], []; D = papers.Desk([home], jobs.append, None, None, lambda kind, id: chosen.append((kind, id)) or "готово")
D.at = next(i for i, r in enumerate(D.rows) if r.text == "Модели"); D.feed(b"\r")
assert [r.group for r in D.rows][0] == models.TITLES["mind"] and [r.label for r in D.rows].count("● выбрана") == 4 and "выбрать" in D.hint() and D.list_() is None
D.at = next(i for i, r in enumerate(D.rows) if r.value == "file:Big"); D.feed(b"\r"); jobs.pop()(); assert chosen == [("mind", "file:Big")] and D.said == "готово"
D.feed(b"\x1b[3~"); D.feed(b"+"); D.feed(b" "); D.feed(b"\x1b[2~"); assert not jobs and D.rows; D.feed(b"\x1b[D"); assert not D.trail
print("MODELS OK")
