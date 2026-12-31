"""Which models she thinks, sees, speaks and hears with. The lists are read anew each time, so a new model is there as soon as its file is.

  mind    everything in Ollama that can talk, and the .gguf files in minds/ and qwen4/ (llama.cpp runs those, see qwen4.py)
  eyes    the mind itself, or another model that looks at pictures for her and tells her what is there
  voice   the folders in voice/models/ that can speak with a given voice (Qwen3-TTS "Base")
  hearing the folders in hearing/models/ that turn speech into words (GigaAM, Whisper), and a Whisper that lies in voice/models/

A choice is a word in the character's own config.json: "own_mind", "eyes_model", "voice_model", "hearing_model". "" is the usual one, a name from "own_minds" that one, "ollama:NAME" and "file:NAME" what was found, "none" no model at all: its memory is free, and she can do without.
In the console: F4 › Модели, or /модель. She changes while she is awake, see Life.choose_model() in live.py."""
import hashlib, json, os, pathlib, re, struct, subprocess, sys, time, urllib.error, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
MINDS, VOICES, HEARINGS, QWEN4 = HERE / "minds", HERE / "voice/models", HERE / "hearing/models", pathlib.Path(os.environ.get("QWEN4_HOME", HERE / "qwen4"))
SWITCH = "/модель", "/модели", "/model", "/models"  # typed in the console
KINDS = {"mind": "own_mind", "eyes": "eyes_model", "voice": "voice_model", "hearing": "hearing_model"}
WORDS = {"ум": "mind", "mind": "mind", "text": "mind", "image": "eyes", "speech": "voice", "глаза": "eyes", "eyes": "eyes", "картинки": "eyes", "голос": "voice", "voice": "voice", "слух": "hearing", "уши": "hearing", "hearing": "hearing", "ears": "hearing"}
TITLES = {"mind": "Text to text (ум)", "eyes": "Image to text (глаза)", "voice": "Text to speech (голос)", "hearing": "Speech to text (слух)"}
NONE = "none"
LACKS = {"mind": "не отвечает, память свободна", "eyes": "картинок не видит", "voice": "молчит, отвечает текстом", "hearing": "голос не слышит, только текст"}  # what she is like without it
VOICE = "0.6B-Base"  # the usual one
EARS = "gigaam-v4-rnnt"  # and for her hearing
DOOR = "http://localhost:11436"  # where qwen4.py listens
BESIDE = re.compile(r"mmproj|lora|fix", re.I)  # files that belong to a model and are none
LOOK = "Опиши подробно и точно, что на этой картинке, для того, кто её не видит: кто и что на ней, как выглядит, где что находится, что происходит, цвета, настроение. Весь текст на картинке перепиши дословно. Чего не разобрать, о том так и скажи. Ничего не выдумывай."
KEEP = 60  # pictures she remembers the description of
told, known, plain = {}, {}, set()  # (eyes, picture and question) -> what they saw; (host, model) -> what Ollama says about it; models that know no levels of thinking


# --- what there is

def header(file):
    """The notes at the head of a .gguf file, without its long lists."""
    sizes = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
    out = {}
    with open(file, "rb") as f:
        num = lambda c: struct.unpack("<" + c, f.read(struct.calcsize(c)))[0]
        text = lambda: f.read(num("Q")).decode("utf-8", "replace")
        if f.read(4) != b"GGUF":
            raise ValueError("no GGUF file")
        num("I"), num("Q")

        def value(kind):
            if kind == 8:
                return text()
            if kind != 9:
                return num(sizes[kind])
            kind, n = num("I"), num("Q")
            if kind in sizes:
                f.seek(n * struct.calcsize(sizes[kind]), 1)
            else:
                for _ in range(n):
                    f.seek(num("Q"), 1) if kind == 8 else value(kind)
        for _ in range(num("Q")):
            key = text()
            out[key] = value(num("I"))
    return out


def files():
    """{name: {"model": path, "eyes": path or None, "over": [paths], "size": bytes}} for llama.cpp."""
    out = {}

    def add(name, model, beside):
        parts = sorted(model.parent.glob(model.name.replace("-00001-of-", "-*-of-"))) if "-00001-of-" in model.name else [model]
        whole = re.search(r"-00001-of-(\d+)", model.name)
        if whole and len(parts) < int(whole[1]):
            return  # not all of it is here yet
        out[name] = {"model": model, "eyes": next((b for b in beside if "mmproj" in b.name.lower()), None), "over": [b for b in beside if "mmproj" not in b.name.lower()], "size": sum(p.stat().st_size for p in parts)}
    first = lambda those: [f for f in those if not BESIDE.search(f.name) and not re.search(r"-(?!00001)\d{5}-of-", f.name)]
    old = sorted((QWEN4 / "model").glob("*.gguf"))
    for m in first(old)[:1]:
        add("qwen4", m, [f for f in old if BESIDE.search(f.name)])
    for m in first(sorted(MINDS.glob("*.gguf"))):
        add(re.sub(r"-00001-of-\d+$", "", m.stem), m, [])
    for d in sorted(p for p in MINDS.glob("*") if p.is_dir() and not p.name.startswith(".")):
        all_ = sorted(d.glob("*.gguf"))
        for m in first(all_):
            add(d.name if len(first(all_)) == 1 else re.sub(r"-00001-of-\d+$", "", m.stem), m, [f for f in all_ if BESIDE.search(f.name)])
    return out


def able(f):
    """(what a file of files() can do, as Ollama would say it; its longest text in tokens; whether it is made of many experts)."""
    try:
        h = header(f["model"])
    except (OSError, ValueError, KeyError, struct.error):
        return ["completion"], None, False
    kind, form = h.get("general.architecture", ""), h.get("tokenizer.chat_template") or ""
    return ["completion", *(["vision"] if f["eyes"] else []), *(["tools"] if "tools" in form else []), *(["thinking"] if "think" in form or "reasoning" in form else [])], h.get(f"{kind}.context_length"), bool(h.get(f"{kind}.expert_count"))


def ask(host, path, data=None, timeout=3):
    r = urllib.request.Request(host + path, None if data is None else json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as f:
        return json.loads(f.read() or b"{}")


def about(c):
    """What the model of these settings can do: {"capabilities", "context"}, or {} if nobody answers. Asked once."""
    if c.get("off"):
        return {}
    key = c.get("host"), c.get("model")
    if key not in known:
        try:
            d = ask(c["host"], "/api/show", {"model": c["model"]}, 10)
            known[key] = {"capabilities": d.get("capabilities") or [], "context": next((v for k, v in (d.get("model_info") or {}).items() if k.endswith(".context_length") and isinstance(v, int)), None)}
        except (OSError, ValueError, KeyError):
            return {}
    return known[key]


def can(c, what):
    """Whether it can do that. If nobody knows: as if it could."""
    those = about(c).get("capabilities")
    return not those or what in those


def fit(c):
    """Not more room than the model has."""
    if (most := about(c).get("context")) and most < c.get("num_ctx", 0):
        c["num_ctx"] = most
    return c


def voices():
    """{name: bytes}"""
    out = {}
    for d in sorted(p for p in VOICES.glob("*") if p.is_dir() and not p.name.startswith(".")):
        try:
            if json.loads((d / "config.json").read_text()).get("tts_model_type") == "base" and (d / "speech_tokenizer/model.safetensors").exists() and (big := list(d.glob("*.safetensors"))):
                out[d.name] = sum(f.stat().st_size for f in big)
        except (OSError, ValueError):
            continue
    return out


def more_room(name):
    """Megabytes the voice needs beyond what the usual one does."""
    have = voices()
    return max(0, have.get(name or VOICE, 0) - have.get(VOICE, 0)) // 2 ** 20 if VOICE in have else 0


def hearings():
    """{name: (folder, bytes)} of what hearing/server.py can run."""
    out = {}
    for d in sorted(p for where in (HEARINGS, VOICES) for p in where.glob("*") if p.is_dir() and not p.name.startswith(".")):
        try:
            kind, big = (json.loads((d / "config.json").read_text()).get("architectures") or [""])[0], list(d.glob("*.safetensors"))
            parts = d / "model.safetensors.index.json"
            whole = all((d / f).exists() for f in set(json.loads(parts.read_text())["weight_map"].values())) if parts.exists() else (d / "model.safetensors").exists()
            if whole and (kind.startswith("GigaAM") or kind == "WhisperForConditionalGeneration" and (d / "preprocessor_config.json").exists()):
                out.setdefault(d.name, (d, sum(f.stat().st_size for f in big)))
        except (OSError, ValueError, KeyError):
            continue
    return out


def ears(name):
    """(the folder of the model she hears with, megabytes it needs beyond what the usual one does), or (None, 0). name: the choice; what is gone counts as the usual one, and without that any other."""
    have = hearings()
    n = next((n for n in (name, EARS, *have) if n in have), None)
    return (have[n][0], max(0, have[n][1] - have[EARS][1] if EARS in have else have[n][1]) // 2 ** 20) if n else (None, 0)


def usual(cfg):
    """The settings of "ollama" before any choice was laid over them."""
    return cfg.get("ollama_usual") or cfg["ollama"]


def choices(cfg, kind):
    """[{"id", "name", "note", "now"}] of what can be chosen now. cfg: the settings of the character."""
    gb = lambda n: f"{n / 2 ** 30:.1f} ГБ".replace(".", ",")
    now, base, out = cfg.get(KINDS[kind]) or "", usual(cfg), []
    if kind == "voice":
        out = [{"id": "" if n == VOICE else n, "name": n, "note": gb(size)} for n, size in voices().items()]
    elif kind == "hearing":
        out = [{"id": "" if n == EARS else n, "name": n, "note": gb(size)} for n, (_, size) in hearings().items()]
    else:
        short = lambda n: n.removesuffix(":latest")
        try:
            there = {short(m["name"]): m for m in ask(base["host"], "/api/tags")["models"]}
        except (OSError, ValueError, KeyError):
            there = {}
        if kind == "eyes":
            out.append({"id": "", "name": "смотрит сам ум", "note": "без посредника"})
        elif short(base["model"]) not in there:
            out.append({"id": "", "name": base.get("called") or base["model"], "note": "Ollama не отвечает или модели в ней нет"})
        for n, m in sorted(there.items(), key=lambda x: (x[0] != short(base["model"]), x[0].casefold())):
            does = (about({"host": base["host"], "model": m["name"]}).get("capabilities")) or ["completion"]
            if "completion" in does and (kind == "mind" or "vision" in does):
                own = kind == "mind" and n == short(base["model"])
                out.append({"id": "" if own else f"ollama:{n}", "name": (own and base.get("called")) or n.rsplit("/", 1)[-1].replace("-GGUF", ""), "note": f"Ollama, {gb(m.get('size', 0))}" + skills(does)})
        named = {v.get("model"): k for k, v in (cfg.get("own_minds") or {}).items()}
        for n, f in files().items():
            does = able(f)[0]
            if kind == "mind" or "vision" in does:
                k = named.get(n)
                out.append({"id": k or f"file:{n}", "name": (k and cfg["own_minds"][k].get("called")) or n, "note": f"llama.cpp, {gb(f['size'])}" + skills(does)})
    out.append({"id": NONE, "name": "нет", "note": LACKS[kind]})
    if now not in [x["id"] for x in out]:
        out.append({"id": now, "name": now.partition(":")[2] or now, "note": "выбрано, но сейчас этой модели нет"})
    return [{**x, "now": x["id"] == now} for x in out]


def skills(does):
    lacks = [w for k, w in (("vision", "глаз"), ("tools", "инструментов")) if k not in does]
    return ", без " + " и ".join(lacks) if lacks else ""


# --- the choice

def resolve(id, cfg):
    """What a choice means for the settings under "ollama". {}: the usual model."""
    minds, (where, _, name) = cfg.get("own_minds") or {}, id.partition(":")
    if id == NONE:
        return {"off": True, "model": "", "called": "ум выключен"}
    if id in minds:
        return minds[id]
    if where == "ollama" and name:
        return {"model": name, "called": name, "without_eyes": name}
    if where == "file" and name:
        door = next((m for m in minds.values() if m.get("service")), {})
        return {"host": door.get("host", DOOR), "model": name, "called": name, "without_eyes": name, "service": door.get("service", "soulkit-qwen4")}
    return {}


def lay(cfg):
    """Lays the choices of a character over the settings, see character.settings()."""
    if isinstance(cfg.get("ollama"), dict):
        cfg["ollama_usual"] = base = cfg["ollama"]
        cfg["ollama"] = {**base, **resolve(cfg.get("own_mind") or "", cfg)}  # what is not Ollama speaks the same language, see qwen4.py
        if (id := cfg.get("eyes_model")) and (e := resolve(id, cfg)):
            e = {"host": base.get("host"), **e}
            if e.get("off") or (e["host"], e["model"]) != (cfg["ollama"].get("host"), cfg["ollama"].get("model")):
                cfg["ollama"]["eyes"] = e
    return cfg


def used(cfg):
    """[(what for, the model)]: what she thinks, sees, speaks and hears with now, for the board with the numbers."""
    c, name = cfg.get("ollama") or {}, lambda c: "нет" if c.get("off") else (c.get("called") or c.get("model") or "нет").removesuffix(":latest").rsplit("/", 1)[-1].replace("-GGUF", "").split(", ")[0]
    eyes, voice, heard = c.get("eyes"), cfg.get("voice_model") or VOICE, cfg.get("hearing_model")
    ears_ = None if heard == NONE or not cfg.get("hearing") else ears(heard)[0]
    return [("Ум (текст)", name(c)), ("Глаза", name(eyes) if eyes else "нет" if c.get("off") or not can(c, "vision") else "тот же ум"),
            ("Голос", "нет" if voice == NONE or not cfg.get("voice") else voice if voice in voices() else "нет"), ("Слух", ears_.name if ears_ else "нет")]


def find(cfg, kind, said):
    """The choice somebody means by a number of the list, a name or a piece of one. ValueError: none, or several."""
    those, s = choices(cfg, kind), " ".join(said.split()).casefold()
    if s.isdigit() and 0 < int(s) <= len(those):
        return those[int(s) - 1]
    if s in ("выкл", "выключить", "off", "ничего", "без"):
        s = NONE
    if s in ("usual", "обычный", "обычная", "обычные"):
        return next(x for x in those if not x["id"])
    hits = [x for x in those if s and s in (x["id"].casefold(), x["name"].casefold())] or [x for x in those if s and (s in x["name"].casefold() or s in x["id"].casefold())]
    if len(hits) != 1:
        raise ValueError("такой модели в списке нет" if not hits else "подходит несколько: " + ", ".join(x["name"] for x in hits))
    return hits[0]


def save(home, kind, id):
    """Into the character's own config.json. Returns what stood there."""
    file = pathlib.Path(home) / "config.json"
    own = json.loads(file.read_text()) if file.exists() else {}
    was, own[KINDS[kind]] = own.get(KINDS[kind], ""), id
    new = file.with_name(file.name + ".tmp")
    new.write_text(json.dumps(own, ensure_ascii=False, indent=2) + "\n")
    new.replace(file)
    return was


def listed(cfg):
    """The lists for the console."""
    out = []
    for kind, title in TITLES.items():
        out += [f"{title}:", *(f"  {'●' if x['now'] else ' '} {n}. {x['name']} ({x['note']})" for n, x in enumerate(choices(cfg, kind), 1))]
    return "\n".join([*out, "Выбрать: /модель ум 2, /модель глаза 1, /модель голос 1, /модель слух 1. Или стрелками: F4 › Модели"])


def start(c):
    """Whoever runs the .gguf files is up. Returns whether it answers."""
    if c.get("off") or not c.get("service"):
        return True
    for how in (lambda: subprocess.run(["systemctl", "--user", "start", c["service"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20), lambda: subprocess.Popen([sys.executable, HERE / "qwen4.py"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)):
        try:
            how()
        except (OSError, subprocess.SubprocessError):
            continue
        for _ in range(20):
            try:
                return bool(ask(c["host"], "/api/version"))
            except (OSError, ValueError):
                time.sleep(.25)
    return False


def put_away(c):
    """Out of the memory: there is hardly room for two."""
    if c.get("off"):
        return
    try:
        ask(c["host"], "/api/generate", {"model": c["model"], "keep_alive": 0}, 30)
    except (OSError, ValueError, KeyError):
        pass


# --- other eyes

def see(cfg, messages):
    """The same messages for a mind that does not look itself: instead of each picture stands what the chosen eyes see in it."""
    if not any(m.get("images") for m in messages):
        return messages
    eyes = cfg.get("eyes")
    shut = bool(eyes and eyes.get("off"))
    eyes = None if shut else eyes
    if not eyes and not shut and can(cfg, "vision"):
        return messages
    out = []
    for m in messages:
        if m.get("images"):
            m, text = {k: v for k, v in m.items() if k != "images"}, []
            for x in messages[len(out)]["images"]:
                text.append(tell(eyes, x, str(m.get("content") or ""), cfg) if eyes else "Картинку показали, но твои глаза сейчас выключены в настройках. Скажи честно, что не видишь её." if shut else "Картинку показали, но у твоего нынешнего ума нет глаз. Скажи честно, что не видишь её.")
            m["content"] = str(m.get("content") or "") + "".join(f"\n[Картинка. Вот что видят твои глаза: {t}]" if eyes else f"\n[{t}]" for t in text)
        out.append(m)
    return out


def tell(eyes, picture, asked, cfg):
    key = eyes["host"], eyes["model"], hashlib.sha256((picture + asked).encode()).hexdigest()
    if key not in told:
        start(eyes)
        q = LOOK + (f"\nОб этой картинке говорят так, обрати внимание на то, о чём спрашивают: «{asked[-600:]}»" if asked.strip() else "")
        try:
            d = ask(eyes["host"], "/api/chat", {"model": eyes["model"], "stream": False, "think": False, "keep_alive": "5m" if eyes["host"] == cfg.get("host") else 0, "options": {"num_ctx": 8192, "num_predict": 900, "temperature": .2}, "messages": [{"role": "user", "content": q, "images": [picture]}]}, 300)
            words = (d.get("message") or {}).get("content", "").strip()
        except (OSError, ValueError) as e:
            why = e.read().decode(errors="replace")[:200] if isinstance(e, urllib.error.HTTPError) else e
            print("глаза:", eyes["model"], why, flush=True)
            words = ""
        if not words:
            return "ничего, они сейчас не открылись. Скажи честно, что не разглядела."
        print(f"глаза: {eyes.get('called') or eyes['model']}:", " ".join(words.split())[:160], flush=True)
        while len(told) >= KEEP:
            told.pop(next(iter(told)))
        told[key] = words
    return told[key]
