#!/usr/bin/env python3
"""The larger part of setup.sh: asks, brings, checks. Not to be started by itself: setup.sh makes the Python it runs with.

First all the questions, then the mods for Resonite, then what takes long. Each step looks first at what is there, so it can be started again at any time."""
import argparse, datetime, functools, hashlib, importlib.metadata, json, os, pathlib, re, shutil, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import first_steps, install_mcplink, names

RU = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").startswith("ru")
TTY = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
UV = ROOT / ".tools/uv"
OLLAMA = os.environ.get("SOULKIT_OLLAMA", "http://localhost:11434")
APP = "2519830"  # Resonite in Steam
LOADER = "https://github.com/resonite-modding-group/ResoniteModLoader/releases/download/5.0.6/"
LOADER_FILES = {"Libraries/ResoniteModLoader.dll": "5cf9d250b9f9c0e7f297818652ce2bbbb8af84d0541006cc4d8e71cea49aba33", "rml_libs/0Harmony.dll": "ae276832ebb3e610b508543ca2df686f2c1375358347f87d058b37a14a60c6f7"}
FASTER = ["faster-qwen3-tts==0.5.4", "qwen-tts-hf", "transformers==5.15.1", "tokenizers==0.22.2"]  # see voice/fast.py
# program: (needed or for what, its package for pacman, apt, dnf)
PROGRAMS = {"ffmpeg": ("", "ffmpeg", "ffmpeg", "ffmpeg-free"), "pactl": ("", "libpulse", "pulseaudio-utils", "pulseaudio-utils"), "gnuplot": ("plots|графики", "gnuplot", "gnuplot-nox", "gnuplot"),
            "bwrap": ("plots, facts about pictures|графики, сведения о картинках", "bubblewrap", "bubblewrap", "bubblewrap"), "rsvg-convert": ("formulas|формулы", "librsvg", "librsvg2-bin", "librsvg2-tools"),
            "exiftool": ("facts about pictures|сведения о картинках", "perl-image-exiftool", "libimage-exiftool-perl", "perl-Image-ExifTool"),
            "cmake": ("things with physics|вещи с физикой", "cmake", "cmake", "cmake"), "c++": ("things with physics|вещи с физикой", "gcc", "g++", "gcc-c++")}
# mind: (what get_models.sh calls it, its name in Ollama or None, GB of disk with voice, ears and packages)
MINDS = {"large": ("mind", "soulkit-eyes", 52), "qwen4": (None, None, 52), "small": ("small-mind", "soulkit-small", 25)}
OWN_ACCOUNT_ONLY = ("body", "voice_device", "open_home", "roam", "alerts_file", "resonite", "autostart", "caretaker", "wikipedia")


def t(en, ru):
    return ru if RU else en


def paint(code, s):
    return f"\033[{code}m{s}\033[0m" if TTY else s


def head(s):
    print("\n" + paint("1;35", f"== {s}"), flush=True)


def ask(words, usual, yes=False):
    """An answer, or the usual one for Enter."""
    if yes:
        return usual
    try:
        return input(f"{words} {paint('2', f'[{usual}]')}: ").strip() or usual
    except EOFError:
        sys.exit("\n" + t("No more answers. Without questions: ./setup.sh --yes", "Ответов больше нет. Без вопросов: ./setup.sh --yes"))


def agrees(words, usual=True, yes=False):
    a = ask(words, t("yes", "да") if usual else t("no", "нет"), yes).lower()
    return a[0] in "yд1" if a else usual


def choose(words, options, usual, best, yes=False):
    """options: {key: text}. By number. usual: what Enter takes, best: what is recommended."""
    keys = list(options)
    if yes:
        return usual
    print(words)
    for i, k in enumerate(keys, 1):
        print(f"  {paint('1;36', i)}  {options[k]}" + (paint("32", t("   <- recommended", "   <- советую")) if k == best else ""))
    while True:
        a = ask(t("Number", "Номер"), str(keys.index(usual) + 1))
        if a.isdigit() and 0 < int(a) <= len(keys):
            return keys[int(a) - 1]


def run(*cmd, **k):
    """A command whose words go to the terminal. True if it went well."""
    return subprocess.run([str(c) for c in cmd], cwd=ROOT, **k).returncode == 0


# --- what is there

def card():
    """(name, MB of video memory) of the largest NVIDIA card, or None."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20)
        rows = [line.rsplit(",", 1) for line in out.stdout.strip().splitlines()] if out.returncode == 0 else []
        return max(((n.strip(), int(m)) for n, m in rows), key=lambda c: c[1], default=None)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def in_ollama():
    """The names of the models in Ollama, or None if it does not answer."""
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=4) as r:
            return {m["name"].removesuffix(":latest") for m in json.load(r)["models"]}
    except (OSError, ValueError, KeyError):
        return None


def options(steam=None):
    """What Steam starts Resonite with, for each user of Steam here: a list, empty if nobody has set anything. Only read."""
    out = []
    for s in steam or install_mcplink.STEAM[:1] + install_mcplink.STEAM[2:]:
        for f in s.glob("userdata/*/config/localconfig.vdf"):
            text = f.read_text(errors="replace")
            for m in re.finditer(rf'^(\s*)"{APP}"\s*\n\1\{{\n(.*?)^\1\}}', text, re.M | re.S):
                out += re.findall(r'^\s*"LaunchOptions"\s+"((?:[^"\\]|\\.)*)"', m[2], re.M)
    return out


def shared():
    return json.loads((ROOT / "config.json").read_text())


def lacking(folder, wanted):
    """The packages of a requirements file that are missing in a folder with a Python of its own, or have another version."""
    code = "import importlib.metadata as m, json; print(json.dumps({d.metadata['Name'].lower().replace('_', '-'): d.version for d in m.distributions()}))"
    p = subprocess.run([folder / ".venv/bin/python", "-c", code], capture_output=True, text=True) if (folder / ".venv/bin/python").exists() else None
    if not p or p.returncode:
        return ["Python"]
    there, out = json.loads(p.stdout), []
    for line in wanted.read_text().splitlines():
        name, _, version = line.strip().partition("==")
        if name and not name.startswith("#") and (there.get(name.lower().replace("_", "-")) is None or version and there[name.lower().replace("_", "-")].split("+")[0] != version):
            out.append(line.strip())
    return out


# --- the character

def known(home):
    """The character as it is now: its character.json with the name that was chosen last."""
    return names.lay(json.loads((home / "character.json").read_text()), settings(home).get("renamed"))[0]


def settings(home):
    try:
        return json.loads((home / "config.json").read_text())
    except (OSError, ValueError):
        return {}


def rename(home, name, latin, forms):
    """Another name, see names.py: it stands in the settings, the files of the character stay as they are. Who has lived already is told about it."""
    made, now, lived = json.loads((home / "character.json").read_text()), settings(home), (home / "state.json").exists()
    old = known(home)
    new = names.new(name, True, latin, forms, str(datetime.date.today()) if lived else "", [*((now.get("renamed") or {}).get("was") or ()), old["name"], old["latin"]] if lived else ())
    now.pop("renamed", None)
    if name != made["name"] or lived:
        now["renamed"] = new
    (home / "config.json").write_text(json.dumps(now, ensure_ascii=False, indent=2) + "\n")


def settle(home, mind, senses):
    """Which mind, and whether with voice and ears: into the character's own config.json. What somebody has set there by hand stays."""
    file, small = home / "config.json", json.loads((ROOT / "own_account/config.example.json").read_text())
    now = json.loads(file.read_text()) if file.exists() else {}
    if mind == "small":
        now = {**{k: v for k, v in small.items() if k not in OWN_ACCOUNT_ONLY}, **now}
        now["ollama"] = {**small["ollama"], **(now.get("ollama") or {})}
    else:
        now = {k: v for k, v in now.items() if k in OWN_ACCOUNT_ONLY or v != small.get(k)}
        if (now.get("ollama") or {}).get("model") == small["ollama"]["model"]:
            now.pop("ollama")
    now["own_mind"] = "qwen4" if mind == "qwen4" else ""
    for k in ("voice", "hearing"):
        now.pop(k, None)
        if not senses:
            now[k] = False
    file.write_text(json.dumps(now, ensure_ascii=False, indent=2) + "\n")


def settled(home):
    """(mind, voice and ears) as they are set now; the mind is None if nothing was chosen yet."""
    try:
        now = json.loads((home / "config.json").read_text())
    except (OSError, ValueError):
        now = {}
    mind = "qwen4" if now.get("own_mind") == "qwen4" else "small" if (now.get("ollama") or {}).get("model") == "soulkit-small" else "large" if "own_mind" in now else None
    return mind, now.get("voice", True) and now.get("hearing", True)


# --- Resonite

def loader(resonite):
    """Puts ResoniteModLoader into Resonite if there is none. One that is there is left alone, whichever version it is."""
    missing = {f: s for f, s in LOADER_FILES.items() if not (resonite / f).exists()}
    for f, s in missing.items():
        with urllib.request.urlopen(LOADER + f.rsplit("/", 1)[1], timeout=60) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != s:
            raise SystemExit(f"{f}: " + t("the checksum is wrong, it was thrown away.", "контрольная сумма не та, файл выброшен."))
        (resonite / f).parent.mkdir(exist_ok=True)
        (resonite / f).write_bytes(data)
    return bool(missing)


def runs():
    return subprocess.run(["pgrep", "-f", "Renderite"], stdout=subprocess.DEVNULL).returncode == 0


def mods(resonite, yes=False):
    while runs():
        if yes or ask(t("Resonite is running. Close it and press Enter, or type s to skip this step", "Resonite запущен. Закрой его и нажми Enter, или введи s, чтобы пропустить этот шаг"), "Enter").lower() == "s":
            return print(t("Skipped. Close Resonite and start ./setup.sh again.", "Пропущено. Закрой Resonite и запусти ./setup.sh ещё раз."))
    try:
        print("ResoniteModLoader: " + (t("installed", "установлен") if loader(resonite) else t("is there already", "уже есть")))
        said = install_mcplink.install(resonite, runs=False).split("\n")[0]
        old = re.search(r"kept as (.+\.dll)", said)
        print("McpLink: " + (t("is there already", "уже есть") if said.endswith("already.") else t("installed", "установлен") + (t(f"; the old one is kept beside the game as {old[1]}", f"; старый сохранён в папке игры как {old[1]}") if old else "")))
    except (SystemExit, OSError) as e:
        print(paint("33", str(e)))


# --- the programs of the system

def system(mind, yes):
    """Offers to install what is missing. Shows each command, and only runs it after a yes; the password goes to sudo, not to this program."""
    missing = [p for p in PROGRAMS if not shutil.which(p)]
    how = next(((i, c) for i, (m, c) in enumerate((("pacman", "sudo pacman -S --needed"), ("apt-get", "sudo apt-get install"), ("dnf", "sudo dnf install")), 1) if shutil.which(m)), None)

    def offer(why, cmd):
        print(f"{why}\n  {paint('1', cmd)}")
        if yes:
            return print(t("Not run without you: it changes the system.", "Без тебя не запускаю: это меняет систему."))
        if agrees(t("Run it?", "Запустить?")):
            run("sh", "-c", cmd)
    if missing:
        names = ", ".join(missing)
        if how:
            offer(t(f"Missing programs: {names}", f"Не хватает программ: {names}"), f"{how[1]} " + " ".join(dict.fromkeys(PROGRAMS[p][how[0]] for p in missing)))
        else:
            print(t(f"Please install: {names}", f"Установи, пожалуйста: {names}"))
    if MINDS[mind][0] and not shutil.which("ollama"):
        arch = how and how[0] == 1
        offer(t("Ollama, which runs the mind, is missing.", "Нет Ollama, в которой живёт ум."), "sudo pacman -S --needed ollama-cuda && sudo systemctl enable --now ollama" if arch else "curl -fsSL https://ollama.com/install.sh | sh")
    if MINDS[mind][0] and shutil.which("ollama") and in_ollama() is None:
        offer(t("Ollama is there but does not answer.", "Ollama есть, но не отвечает."), "sudo systemctl enable --now ollama && sleep 3")


# --- packages

def packages(fast):
    """Python 3.12 with what voice and ears need. Files that both need lie on the disk once."""
    good = True
    for part in ("voice", "hearing"):
        home = ROOT / part
        need = lacking(home, home / "requirements.txt")
        if need:
            print(t(f"{part}: installing, several GB the first time", f"{part}: устанавливаю, в первый раз это несколько ГБ"), flush=True)
            if need == ["Python"] and not run(UV, "venv", "-q", "--clear", "--seed", "--python", "3.12", home / ".venv"):
                good = False
                continue
            good &= run(UV, "pip", "install", "--python", home / ".venv/bin/python", "-r", home / "requirements.txt")
        else:
            print(f"{part}: " + t("is all there", "всё на месте"))
    if fast and good and not (ROOT / "voice/faster/faster_qwen3_tts").exists():
        no = ROOT / ".tools/without.txt"  # torch is in voice/.venv already
        no.write_text("torch ; sys_platform == 'never'\ntorchaudio ; sys_platform == 'never'\n")
        good &= run(UV, "pip", "install", "--python", ROOT / "voice/.venv/bin/python", "--target", ROOT / "voice/faster", "--override", no, *FASTER)
    return good


# --- the check

def check(mind, senses, resonite, own):
    """[(good, what, what to do)]; good is None for what is only nice to have."""
    import models
    again, out = "./setup.sh", []
    say = lambda good, what, hint="": out.append((good, what, hint))
    gpu, cfg = card(), shared()
    say(bool(gpu), t("graphics card", "видеокарта") + (f": {gpu[0]}, {round(gpu[1] / 1024)} GB" if gpu else ""), t("no NVIDIA driver answers (nvidia-smi)", "драйвер NVIDIA не отвечает (nvidia-smi)"))
    for p, (what, *_) in PROGRAMS.items():
        there = bool(shutil.which(p))
        say(there or (None if what else False), p, "" if there else (t("only needed for: ", "нужно только для: ") + t(*what.split("|")) if what else again))
    miss = [r for r in lacking(ROOT, ROOT / "requirements.txt")]
    say(not miss, t("Python packages", "пакеты Python"), ", ".join(miss[:4]) or again)
    if senses:
        for part, what in (("voice", t("packages of the voice", "пакеты голоса")), ("hearing", t("packages of the ears", "пакеты ушей"))):
            miss = lacking(ROOT / part, ROOT / part / "requirements.txt")
            say(not miss, what, f"{again}   ({', '.join(miss[:3])})")
        say((ROOT / "voice/models" / models.VOICE / "model.safetensors").exists(), t("voice", "голос") + ": Qwen3-TTS 0.6B", "tools/get_models.sh voice")
        say((ROOT / "hearing/models" / models.EARS / "model.safetensors").exists(), t("ears", "уши") + ": GigaAM v4", "tools/get_models.sh ears")
        if mind == "small":
            say((ROOT / "voice/faster/faster_qwen3_tts").exists(), t("quick engine of the voice", "быстрый движок голоса"), again)
    if mind == "qwen4":
        say("qwen4" in models.files() and any(models.QWEN4.glob("llama/llama-b*/llama-server")), t("mind", "ум") + ": Qwen4 35B", "tools/get_qwen4.sh")
    else:
        there = in_ollama()
        say(there is not None, "Ollama", t("does not answer. Start it: sudo systemctl enable --now ollama", "не отвечает. Запустить: sudo systemctl enable --now ollama"))
        if there is not None:
            name = MINDS[mind][1]
            say(name in there, t("mind", "ум") + f": {name}", f"tools/get_models.sh {MINDS[mind][0]}")
    say(cfg["host_name"] != "YourName", t("whose character: ", "чей персонаж: ") + cfg["host_name"], again)
    if not own:
        say(bool(resonite), "Resonite", t("not found; without it the character lives in the terminal", "не найден; без него персонаж живёт в терминале"))
        if resonite:
            say(all((resonite / f).exists() for f in LOADER_FILES), "ResoniteModLoader", again)
            mod, want = resonite / "rml_mods/McpLink.dll", (ROOT / "mcplink/McpLink.dll.sha256")
            if want.exists():
                say(mod.exists() and hashlib.sha256(mod.read_bytes()).hexdigest() == want.read_text().split()[0], "McpLink", again)
            say(any(install_mcplink.OPTIONS in o for o in options()), t("launch options of Resonite", "параметры запуска Resonite"), t("in Steam: Resonite > Properties > Launch options, add: ", "в Steam: Resonite > Свойства > Параметры запуска, добавь: ") + install_mcplink.OPTIONS)
    return out


def show(rows):
    head(t("Check", "Проверка"))
    for good, what, hint in rows:
        mark = paint("32", "✓") if good else paint("33", "–") if good is None else paint("31", "✗")
        print(f"  {mark} {what}" + (f"   {hint}" if not good and hint else ""))
    bad = sum(1 for g, *_ in rows if g is False)
    print("\n" + (paint("1;32", t("All is well.", "Всё в порядке.")) if not bad else paint("1;33", t(f"Not ready yet: {bad}, see ✗ above.", f"Ещё не готово: {bad}, смотри ✗ выше."))))
    return not bad


# --- all of it

def served():
    """Whether the character of this folder wakes with the computer."""
    try:
        import service
        s = service.mine()[0]
        return s.there() and s.enabled()
    except (OSError, ValueError, KeyError):
        return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--yes", action="store_true")
    a = p.parse_args()
    cfg, gpu, resonite = shared(), card(), install_mcplink.found()
    home = ROOT / "characters" / cfg["character"]
    mind, senses = settled(home)
    mb = gpu[1] if gpu else 0
    best = "large" if mb > 28000 else "qwen4" if mb > 20000 else "small"
    body = lambda: json.loads((home / "config.json").read_text()).get("body") if (home / "config.json").exists() else None
    if a.check:
        sys.exit(not show(check(mind or "large", senses, resonite, body() == "user")))
    ask_, yes = functools.partial(ask, yes=a.yes), a.yes

    head(t("Your computer", "Твой компьютер"))
    print(f"{gpu[0]}, {round(mb / 1024)} GB" if gpu else paint("33", t("I see no NVIDIA card. The voice needs one, and the mind will be slow without it.", "Видеокарты NVIDIA не видно. Голосу она нужна, а ум без неё будет медленным.")))
    print(f"Resonite: {resonite or t('not found; the character can live in the terminal', 'не найден; персонаж может жить в терминале')}")

    head(t("The mind", "Ум"))
    mind = choose(t("Which one shall think? You can change it later.", "Какой будет думать? Потом можно поменять."), {
        "large": t("Qwen3.8 27B: knows its character best. For 32 GB of video memory", "Qwen3.8 27B: лучше всех держит характер. Для 32 ГБ видеопамяти"),
        "qwen4": t("Qwen4 35B: for 24 GB, and 32 GB of ordinary memory", "Qwen4 35B: для 24 ГБ и 32 ГБ обычной памяти"),
        "small": t("Qwen3.5 9B: for 11 GB, fewer skills", "Qwen3.5 9B: для 11 ГБ, умений меньше")}, mind or best, best, yes)
    senses = agrees(t("Shall the character speak aloud and hear you? If not, you talk only by typing, as in a chat", "Персонаж должен говорить вслух и слышать тебя? Если нет, общаться можно только текстом, как в чате"), senses, yes)
    need, free = MINDS[mind][2] if senses else MINDS[mind][2] - 15, shutil.disk_usage(ROOT).free // 10**9
    print(t(f"This may take up to {need} GB of disk; {free} GB are free.", f"На диске это займёт до {need} ГБ; свободно {free} ГБ."))
    if free < need and not agrees(t("That may not be enough. Go on?", "Может не хватить. Продолжить?"), False, yes):
        return 1

    head(t("The character", "Персонаж"))
    c = known(home)
    latin, forms = c["latin"], None
    name = ask_(t("Name, in Russian letters if there is one", "Имя"), c["name"])
    while not names.valid(name):
        name = ask(t("2 to 24 letters, please", "От 2 до 24 букв, пожалуйста"), c["name"])
    if name != c["name"]:
        latin = ask(t("The name in Latin letters", "Имя латинскими буквами"), names.latin(name))
        while not re.fullmatch(r"[A-Za-z][A-Za-z0-9 _-]*", latin):
            latin = ask(t("Only Latin letters, please", "Только латинские буквы, пожалуйста"), "")
    she = t("she", "она"), t("he", "он")
    who = ask_(t("She or he?", "Она или он?"), she[cfg["character_is"] == "he"]).lower()
    he = who[0] == "h" or who in ("он", "м")
    if name != c["name"]:
        forms = names.cases(name, he)
        if not name.isascii():
            while True:
                said = [x.strip() for x in ask(t("The forms of the name in Russian (Enter if they are right)", "Имя по падежам: кто, кого, кому, вижу кого, с кем (Enter, если верно)"), ", ".join(forms)).split(",")]
                if len(said) == 5 and all(said):
                    forms = said
                    break

    head(t("You", "Ты"))
    fresh = cfg["host_name"] == "YourName"
    host = ask_(t("Your name in Resonite", "Твоё имя в Resonite"), cfg["host_name"])
    id = ask_(t("Your user id there (on your profile page, begins with U-)", "Твой id там (на странице профиля, начинается с U-)"), cfg["host_id"] if host == cfg["host_name"] else f"U-{host}")
    while not id.startswith("U-"):
        id = ask(t("A user id begins with U-", "id начинается с U-"), f"U-{host}")
    ru = ask_(t("What friends call you, in Russian letters: several with commas, the usual name first (- for none)", "Как тебя зовут друзья, русскими буквами: можно несколько через запятую, обычное имя первым (- если никак)"), ", ".join(cfg["host_called"]["ru"]) or "-")
    en = ask_(t("The same in Latin letters", "То же латинскими буквами"), ", ".join(cfg["host_called"]["en"]) or "-")
    you = ask_(t("Do they say he or she about you?", "О тебе говорят он или она?"), t("he", "он") if cfg["host_is"] == "he" else t("she", "она")).lower()
    you_she = you[0] == "s" or you in ("она", "ж")
    own = choose(t("How shall the character come into Resonite?", "Как персонаж придёт в Resonite?"), {
        "host": t("as a creature in your world, under your account (easy)", "зверьком в твоём мире, под твоим аккаунтом (просто)"),
        "own": t("as a user with an account of their own, best on a second computer", "пользователем со своим аккаунтом, лучше на втором компьютере")}, "own" if body() == "user" else "host", "host", yes)
    back = shutil.which("systemctl") and agrees(t("Shall the character wake with the computer? You can change it later: ./service_autostart_on.sh, ./service_autostart_off.sh", "Персонажу просыпаться вместе с компьютером? Поменять можно потом: ./service_autostart_on.sh, ./service_autostart_off.sh"), own == "own" or served(), yes)
    want = own == "host" and resonite and agrees(t("Put the mods the character needs into Resonite (ResoniteModLoader and McpLink)?", "Поставить в Resonite нужные персонажу моды (ResoniteModLoader и McpLink)?"), True, yes)

    system(mind, yes)

    head(t("Writing it down", "Записываю"))
    if forms:
        rename(home, name, latin, forms)
    if not (yes and fresh):  # nobody has said a name yet
        none = lambda s: "" if s == "-" else s
        run(sys.executable, "-B", ROOT / "tools/first_steps.py", "--name", host, "--id", id, "--called-ru", none(ru), "--called", none(en), "--is", "she" if you_she else "he", "--character", "he" if he else "she", "--account", own, stdout=subprocess.DEVNULL)
    settle(home, mind, senses)
    print(t(f"{name}, {'he' if he else 'she'}. Friend: {host}.", f"{name}, {'он' if he else 'она'}. Друг: {host}."))
    if want:
        head(t("Mods for Resonite", "Моды для Resonite"))
        mods(resonite, yes)
    print("\n" + t("That was the last question. The rest takes a while; time for tea. Ctrl+C stops it, ./setup.sh goes on from there.", "Это был последний вопрос. Дальше я долго работаю сам, время пить чай. Ctrl+C остановит, ./setup.sh продолжит с того же места."))

    if senses:
        head(t("Packages for voice and ears", "Пакеты для голоса и ушей"))
        packages(mind == "small")
    head(t("Models", "Модели"))
    parts = (["voice", "ears"] if senses else []) + ([MINDS[mind][0]] if MINDS[mind][0] else [])
    if MINDS[mind][0] and in_ollama() is None:
        parts.pop()
        print(paint("33", t("Ollama does not answer, so the mind has to wait.", "Ollama не отвечает, поэтому ум подождёт.")))
    if parts:
        run("tools/get_models.sh", *parts)
    if mind == "qwen4":
        run("tools/get_qwen4.sh")

    good = show(check(mind, senses, resonite, own == "own"))
    if back != served():
        head(t("The service", "Служба"))
        run(sys.executable, "-B", ROOT / "service.py", "switch", "on" if back else "off")
    if good:
        print(t(f"\nWake {latin}:\n  ./start.sh --console     in the terminal\n  ./start.sh               in the world you have open in Resonite", f"\nРазбудить:\n  ./start.sh --console     в терминале\n  ./start.sh               в мире, который открыт в Resonite"))
        if own == "own":
            print(t("The steps for an account of their own: own_account/README.md", "Что ещё нужно для своего аккаунта: own_account/README.md"))
    return not good


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("\n" + t("Stopped. ./setup.sh goes on from here.", "Остановлено. ./setup.sh продолжит отсюда."))
