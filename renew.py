"""«Обновить» beside «Движок» on the board of metrics.py: the newest code from GitHub, without losing anything that is yours.

look() fetches and works out what would change; apply() does it, called by caretaker.py while nobody is awake. Two kinds of folders:
- a clone (git clone …): it follows the repository it was cloned from. What you changed yourself is merged: your settings and characters keep your values and get what is new.
- a plain folder without that (a ZIP, or a copy that somebody sends): the published history lies in ~/.cache/soulkit/engine.git. Only code is renewed there; settings, characters, worlds and papers stay as they are.
Two branches, switched on the board or in words, see choose(): "stable" takes only finished versions (v1.0, v1.1 …), "latest" everything as it is written. Until somebody chooses, whoever has a finished version stays with those, and whoever has newer code follows it.
versions() is what the board shows. With auto() she renews herself: at the start, at good night, or when nobody has spoken for a while.
Nothing unknown is ever overwritten: code that was never published, so somebody's own or newer, stops the whole update before the first file. What is replaced goes to .update/, the last three times.
New parts for Python (requirements.txt) are installed first. A new McpLink goes into Resonite too, if there is one of ours. Nothing of yours leaves this PC: it only downloads.

  python renew.py [now | branch stable | branch latest | auto on | auto off] [FOLDER]      FOLDER: another SoulKITx on this PC; without a word before it only looks"""
import datetime, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time

HERE = pathlib.Path(__file__).resolve().parent
URL, BRANCH = "https://github.com/ValkaTR/soulkitx.git", "main"
FROM = os.environ.get("SOULKIT_FROM")  # another place to fetch from than GitHub, for a day without internet: a folder with the history, or one file made by "git bundle"
CACHE = pathlib.Path.home() / ".cache/soulkit/engine.git"
PATIENCE, KEEP, BEGUN = 90, 3, time.time()  # seconds for the download; how many times .update/ goes back; when this program began
OURS = re.compile(r"^(?:config\.json|\.gitignore|README[^/]*|claude_rules\.md|radio/README\.md|tests/test_homeworld\.py|(?:characters|world|docs)/.*)$")  # not touched in a plain folder
CODE = re.compile(r"\.(?:py|sh)$")
UPSTREAM = "@{upstream}"
CORE = re.compile(r"^(?:[^/]+\.py|lang/[^/]+/[^/]+\.json)$")  # what makes a version, in a plain folder
VERSION = re.compile(r"^v\d+(?:\.\d+)+$")
STABLE, LATEST = "stable", "latest"
FRESH = 600  # seconds for which versions() believes what it knows
LANG = {"русская": "ru", "english": "en"}["русская"]
NEWS = {"ru": "NEWS.ru.md", "en": "NEWS.md"}  # what is new, in short words for people: one line starting with "- " each, the newest first; lines are only ever added
MODS = "9f2abb7b9a9b", "2481a2b73608", "421fab2bd668", "b5ded3e515f3", "8d00029e1181", "88bc37beeb08", "c42bb93b3922", "5d0cf46a6444", "82f461c470bb"  # older builds of our McpLink, by the beginning of their sum: the one of before the first release, v1.0, the one that closes worlds, the one with voice messages, the one that finds sessions, the one with statuses, the one that waves and walks, the one that sees who is asleep, and the one that hears how loud people are


class Stuck(Exception):
    """It cannot be renewed; the text says why, for people."""


def git(*a, at=None, text=True, fine=(0,)):
    try:
        p = subprocess.run(["git", "-C", str(at or HERE), "-c", "core.quotePath=false", *a], capture_output=True, timeout=PATIENCE, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"})
    except FileNotFoundError:
        raise Stuck("на этом компьютере нет программы git") from None
    except subprocess.TimeoutExpired:
        raise Stuck("GitHub не отвечает") from None
    if p.returncode not in fine:
        raise subprocess.CalledProcessError(p.returncode, a[0], stderr=p.stderr.decode("utf-8", "replace")[-300:])
    return p.stdout.decode("utf-8", "replace") if text else p.stdout


def clone():
    """Whether this folder follows a branch somewhere."""
    try:
        return (HERE / ".git").exists() and bool(git("rev-parse", "--verify", "-q", UPSTREAM, fine=(0, 1, 128)).strip())
    except subprocess.CalledProcessError:
        return False


def fetch(mine):
    """The folder with the history, and its newest version."""
    try:
        if mine:
            git("fetch", "-q", *([FROM, f"+refs/heads/{BRANCH}:{git('rev-parse', '--symbolic-full-name', UPSTREAM).strip()}"] if FROM else []))
            return HERE, git("rev-parse", UPSTREAM).strip()
        if not CACHE.exists():
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=CACHE.parent) as d:
                git("clone", "-q", "--bare", "--single-branch", "-b", BRANCH, FROM or URL, f"{d}/engine.git", at=CACHE.parent)
                os.replace(f"{d}/engine.git", CACHE)
        else:
            git("fetch", "-q", FROM or URL, f"+refs/heads/{BRANCH}:refs/heads/{BRANCH}", "+refs/tags/*:refs/tags/*", at=CACHE)
        return CACHE, git("rev-parse", f"refs/heads/{BRANCH}", at=CACHE).strip()
    except subprocess.CalledProcessError as e:
        print("обновление:", e.stderr, flush=True)
        raise Stuck(f"отсюда не читается: {FROM}" if FROM else "GitHub не отвечает") from None


def note(name, new=None):
    """A small file of its own in .update/: which branch, whether by herself, and what she has told already."""
    f = HERE / ".update" / name
    if new is not None:
        f.parent.mkdir(mode=0o700, exist_ok=True)
        f.write_text(new + "\n")
        return new
    try:
        return f.read_text().strip()
    except OSError:
        return ""


def auto(on=None):
    """Whether she renews herself without being asked; on: from now on."""
    return note("auto", None if on is None else "on" if on else "off") == "on"


def older(a, b, at):
    """Whether a is an ancestor of b, or b itself."""
    return bool(a and b) and git("merge-base", a, b, at=at, fine=(0, 1)).strip() == a


def stable(at, latest):
    """The newest finished version in this history, or None."""
    tag = next((t for t in git("tag", "-l", "v*", "--merged", latest, "--sort=-v:refname", at=at).split() if VERSION.match(t)), None)
    return git("rev-parse", tag + "^{commit}", at=at).strip() if tag else None


def standing(at, latest, mine, first=None):
    """Which published version lies here, or None: somebody's own. Several may have the same code, when only a text was changed: then the one that came with the last update, or the finished one, first."""
    if mine:
        return git("rev-parse", "HEAD").strip()
    have = {}
    for f in (*HERE.glob("*.py"), *HERE.glob("lang/*/*.json")):
        have[f.relative_to(HERE).as_posix()] = sha(f.read_bytes())
    all_ = git("rev-list", latest, at=at).split()
    for c in (*(c for c in (note("at"), first) if c in all_), *all_):
        core = {n: b for b, n in (re.match(r"\d+ \w+ (\w+)\t(.*)", x).groups() for x in git("ls-tree", "-r", c, at=at).splitlines()) if CORE.match(n)}
        if core and all(have.get(n) == b for n, b in core.items()):
            return c
    return None


def branch(used, first, at):
    """The one somebody has chosen, or the one that fits what lies here."""
    if (b := note("branch")) in (STABLE, LATEST):
        return b
    return STABLE if first and older(used, first, at) else LATEST


def named(commit, at):
    """«v1.0 + 7 · 31.12.2026», for people."""
    if not commit:
        return ""
    m = re.match(r"(v[\d.]+)(?:-(\d+)-g\w+)?$", git("describe", "--tags", "--match", "v*", commit, at=at, fine=(0, 128)).strip())
    day = datetime.date.fromisoformat(git("log", "-1", "--format=%cs", commit, at=at).strip())
    return (m[1] + (f" + {m[2]}" if m[2] else "") if m else commit[:7]) + f" · {day:%d.%m.%Y}"


def lines(text):
    return [x[2:].strip() for x in text.splitlines() if x.startswith("- ")]


def here():
    """What is new in the versions that lie here, the newest first."""
    try:
        return lines((HERE / NEWS[LANG]).read_text(encoding="utf-8"))
    except OSError:
        return []


def brought():
    """After an update, once: what it has brought, or []. Whoever has just installed her gets none, for them everything is new."""
    all_, was = here(), note("news")
    if was != str(len(all_)):
        note("news", str(len(all_)))
    return all_[:max(0, len(all_) - int(was))] if was.isdecimal() else []


def compared():
    """{"used", "stable", "latest": names or "", "branch", "newer": the name of the version an update would bring, or "", "ahead": newer than the newest finished one, and follows only those, "news": {language: what is new in it, in short lines}}"""
    mine = clone()
    at, latest = fetch(mine)
    first = stable(at, latest)
    used = standing(at, latest, mine, first)
    b = branch(used, first, at)
    to = first if b == STABLE and first else latest
    there = {k: lines(git("show", f"{to}:{f}", at=at, fine=(0, 128))) for k, f in NEWS.items()}
    return {"news": {k: x[:max(0, len(x) - len(here()))] for k, x in there.items()}, "used": named(used, at), "stable": named(first, at), "latest": named(latest, at), "branch": b,
            "newer": "" if (HERE / ".git").is_file() or older(to, used, at) else named(to, at), "ahead": to != used and older(to, used, at)}


SEEN = {"at": 0, "what": None}  # what versions() knows, and since when
ONCE = threading.Lock()


def versions(wait=0, fresh=FRESH):
    """compared(), or None as long as nothing is known. It looks in the background; wait: whoever asks has so many seconds for it; fresh: so old may the answer be, in seconds."""
    def find():
        with ONCE:
            if time.time() - SEEN["at"] < fresh:
                return
            try:
                what = compared()
            except Exception as e:  # no internet, no git: what was known stays
                print("версии:", str(e)[:200] or repr(e)[:200], flush=True)
                what = SEEN["what"]
            SEEN.update(at=time.time(), what=what)
    if time.time() - SEEN["at"] >= fresh and not os.environ.get("SOULKIT_OFFLINE"):
        t = threading.Thread(target=find, daemon=True)
        if wait or not ONCE.locked():
            t.start()
            t.join(wait)
    return SEEN["what"]


def follows():
    """The branch, as far as it is known without looking anywhere."""
    return b if (b := note("branch")) in (STABLE, LATEST) else (SEEN["what"] or {}).get("branch", LATEST)


def spoken(name):
    """The name of a version as one says it: «v1.1», or for one in between its day."""
    v, _, day = name.partition(" · ")
    return v if VERSION.match(v) else f"от {day}"


def unsaid():
    """What people should hear of by themselves: "brought", an update has come in; "newer", there is one to have; or None."""
    was = note("news")
    if not was:
        note("news", str(len(here())))
    elif was != str(len(here())):
        return "brought"
    new = (SEEN["what"] or {}).get("newer")
    if not new or note("told") == new:
        return None
    try:
        lately = time.time() - (HERE / ".update/told").stat().st_mtime < 86400
    except OSError:
        lately = False
    return None if lately and " + " in new else "newer"  # what is still being written changes every day


def choose(b):
    """From now on this branch."""
    SEEN["at"] = 0
    return note("branch", b)


def sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def joined(base, mine, new):
    """Three versions of a JSON file as one: what somebody changed here stays theirs, everything else is the new one."""
    if not all(isinstance(x, dict) for x in (base, mine, new)):
        return mine if mine != base else new
    out, none = {}, object()
    for k in [*new, *(k for k in mine if k not in new)]:
        b, m, n = (d.get(k, none) for d in (base, mine, new))
        if m is none and b is not none:  # taken out here
            continue
        x = n if m is none or m == b else m if n is none or not isinstance(n, dict) else joined(b if b is not none else {}, m, n)
        if x is not none:
            out[k] = x
    return out


def merged(name, base, mine, new):
    """The file with the changes of both sides, or None if they contradict each other."""
    with tempfile.TemporaryDirectory(prefix="soulkit_merge_") as d:
        files = [pathlib.Path(d) / n for n in ("mine", "base", "new")]
        for f, data in zip(files, (mine, base, new)):
            f.write_bytes(data)
        p = subprocess.run(["git", "merge-file", "-p", *map(str, files)], capture_output=True)
    if not name.endswith(".json"):
        return p.stdout if p.returncode == 0 else None
    try:
        if p.returncode == 0:
            json.loads(p.stdout)
            return p.stdout
        return (json.dumps(joined(*map(json.loads, (base, mine, new))), ensure_ascii=False, indent=2) + "\n").encode()
    except ValueError:
        return None


def look():
    """What an update would do: {"new": version, "write": {name: (bytes, whether it is a program)}, "gone": [names], "kept": [names], "news": [what is new]}, or None if there is nothing. Changes nothing here."""
    mine = clone()
    own = (HERE / ".git").is_file()  # a second working folder of somebody's git, where the code is written: it is newer here than anywhere
    at, new = fetch(mine)
    latest, first = new, stable(at, new)
    used = standing(at, latest, mine, first)
    new = first if first and branch(used, first, at) == STABLE else latest
    if mine and git("rev-list", "--count", f"{UPSTREAM}..HEAD").strip() != "0":
        raise Stuck("в этой папке есть свои изменения, записанные в git, их нужно соединить вручную")
    if new != used and older(new, used, at) or mine and new == used:
        return None  # never back to something older
    known = {}  # {name: every version of it that was ever published}
    for line in git("log", "--format=", "--raw", "--no-abbrev", "--no-renames", new, at=at).splitlines():
        if m := re.match(r":\d+ \d+ (\w+) (\w+) \w\t(.*)", line):
            known.setdefault(m[3], set()).update((m[1], m[2]))
    there = {n: (blob, mode == "100755") for mode, _, blob, n in (re.match(r"(\d+) (\w+) (\w+)\t(.*)", x).groups() for x in git("ls-tree", "-r", new, at=at).splitlines()) if mode.startswith("100")}
    before = {n: blob for _, _, blob, n in (re.match(r"(\d+) (\w+) (\w+)\t(.*)", x).groups() for x in git("ls-tree", "-r", "HEAD").splitlines())} if mine else {}
    read = lambda blob: git("cat-file", "blob", blob, at=at, text=False)
    write, kept = {}, []
    for n, (blob, x) in there.items():
        f = HERE / n
        if not mine and OURS.match(n) or f.is_symlink():
            continue
        if not f.exists():
            if n in before and not CODE.search(n):  # somebody has thrown it away
                continue
            write[n] = read(blob), x
            continue
        have = f.read_bytes()
        if sha(have) == blob:
            continue
        if n in before and before[n] == blob:  # changed only here
            continue
        if sha(have) in known.get(n, ()):
            write[n] = read(blob), x
        elif n in before and (both := merged(n, read(before[n]), have, read(blob))) is not None:
            write[n] = both, x
        elif own:
            return None
        elif CODE.search(n):
            raise Stuck(f"файл {n} здесь свой, такого на GitHub никогда не было. Я ничего не трогаю")
        else:
            kept.append(n)
    gone = [n for n in known if n not in there and not (not mine and OURS.match(n)) and (HERE / n).is_file() and not (HERE / n).is_symlink() and sha((HERE / n).read_bytes()) in known[n]]
    if not mine and not write and not gone or own and not any(CODE.search(n) and (HERE / n).exists() for n in write):
        return None
    if own:
        raise Stuck("это папка разработки, обновления приходят в неё не с GitHub")
    for n, (data, _) in write.items():
        if n.endswith(".py"):
            try:
                compile(data, n, "exec")
            except (SyntaxError, ValueError):
                raise Stuck(f"в новой версии сломан файл {n}") from None
    news = git("log", "--format=%s", f"{used}..{new}", at=at).splitlines() if used else []
    return {"new": new, "mine": mine, "write": write, "gone": gone, "kept": kept, "news": news}


def waits():
    """Whether newer code than the running one lies here already: somebody has put it there."""
    return any(f.stat().st_mtime > BEGUN for f in (*HERE.glob("*.py"), *HERE.glob("lang/*/*.json")))


def parts(data):
    """Install what the new version needs for Python."""
    uv, py = HERE / ".tools/uv", HERE / ".venv/bin/python"
    if not uv.exists() or not py.exists():
        raise Stuck("новой версии нужны новые части: запусти на компьютере ./setup.sh")
    with tempfile.NamedTemporaryFile(suffix=".txt") as f:
        f.write(data)
        f.flush()
        if subprocess.run([str(uv), "pip", "install", "-q", "--python", str(py), "-r", f.name], timeout=600).returncode:
            raise Stuck("новые части для Python не установились")


def apply(plan):
    """Put it in place, all or nothing."""
    if "requirements.txt" in plan["write"]:
        parts(plan["write"]["requirements.txt"][0])
    store = HERE / ".update"
    store.mkdir(mode=0o700, exist_ok=True)
    if not note("news"):
        note("news", str(len(here())))  # the first words after waking are about what has come now
    old = store / f"{time.strftime('%Y-%m-%d_%H-%M-%S')}-{time.time_ns() // 1000 % 10**6:06}"
    old.mkdir()
    done = []
    try:
        for n in [*plan["write"], *plan["gone"]]:
            f = HERE / n
            if f.exists():
                (old / n).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, old / n)
        for n, (data, x) in plan["write"].items():
            f = HERE / n
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_name(f.name + ".tmp")
            tmp.write_bytes(data)
            tmp.chmod(0o755 if x else f.stat().st_mode & 0o777 if f.exists() else 0o644)
            done.append(n)
            os.replace(tmp, f)
        for n in plan["gone"]:
            done.append(n)
            (HERE / n).unlink()
        if plan["mine"]:
            git("reset", "-q", "--mixed", plan["new"])  # only what git remembers; the files stand already
    except BaseException:
        for n in done:  # as it was
            shutil.copy2(old / n, HERE / n) if (old / n).exists() else (HERE / n).unlink(missing_ok=True)
        raise
    note("at", plan["new"])
    for d in sorted(x for x in store.iterdir() if x.is_dir())[:-KEEP]:
        shutil.rmtree(d)


def places():
    """The mods folders of every Resonite this SoulKITx may have to do with: Steam's, and those of characters with an account of their own."""
    sys.path.insert(0, str(HERE / "tools"))
    try:
        import install_mcplink
        out = [r] if (r := install_mcplink.found()) else []
    except ImportError:
        out = []
    finally:
        sys.path.pop(0)
    for f in (HERE / "characters").glob("*/config.json"):
        try:
            words = str(((json.loads(f.read_text(encoding="utf-8")) or {}).get("resonite") or {}).get("command") or "").split()
        except (OSError, ValueError, AttributeError):
            continue
        for w in words:
            start = pathlib.Path(re.sub(r"^\$HOME|^~", str(pathlib.Path.home()), w.strip("\"'")))
            if start.is_absolute() and start.is_file():
                out += [d for d in (start.parent, *start.parent.glob("app/*"), *start.parent.glob("resonite/app/*")) if d.is_dir()]
    out += (pathlib.Path.home() / "soulkit-own/resonite/app").glob("*")  # see own_account/
    return [x for x in dict.fromkeys(pathlib.Path(os.path.realpath(r)) / "rml_mods/McpLink.dll" for r in out) if x.is_file()]


def mods(before, say):
    """A new McpLink in place of an older one of ours. before: the sum of the one that came with the old version. A running Resonite keeps the old one until it starts anew."""
    new = HERE / "mcplink/McpLink.dll"
    try:
        data = new.read_bytes()
        want = (new.parent / "McpLink.dll.sha256").read_text().split()[0]
    except (OSError, IndexError):
        return
    full = lambda d: hashlib.sha256(d).hexdigest()
    if full(data) != want:
        return say("McpLink.dll повреждён, мод остался прежним")
    for f in places():
        have = full(f.read_bytes())
        if have == want or have != before and have[:12] not in MODS:
            continue
        keep = HERE / ".update/McpLink.before.dll"
        keep.parent.mkdir(mode=0o700, exist_ok=True)
        shutil.copy2(f, keep)
        tmp = f.with_name(f.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, f)
        say("новый мод McpLink на месте, он заработает, когда Resonite запустится заново")


def now(say=print):
    """For caretaker.py: everything at once. Returns whether something has changed."""
    try:
        plan = look()
        if not plan:
            say("обновлять нечего: здесь самая новая версия")
            return False
        old = HERE / "mcplink/McpLink.dll"
        before = hashlib.sha256(old.read_bytes()).hexdigest() if old.exists() else None
        apply(plan)
        SEEN["at"] = 0
    except Stuck as e:
        say(f"не обновилась: {e}")
        return False
    except Exception as e:  # she must wake up in any case
        say(f"не обновилась, всё осталось как было: {e!r}"[:300])
        return False
    say(f"новая версия на месте, файлов: {len(plan['write'])}" + (", старые лежат в .update" if plan["write"] else ""))
    for x in plan["news"][:12]:
        say("  · " + x)
    for n in plan["kept"]:
        say(f"  {n}: оставлен твой, новый от него слишком отличается")
    try:
        mods(before, say)
    except OSError as e:
        say(f"мод McpLink не обновился: {e!r}"[:200])
    return True


def main(*words):
    global HERE
    if words and pathlib.Path(words[-1]).is_dir():
        HERE, words = pathlib.Path(words[-1]).resolve(), words[:-1]
        if not (HERE / "live.py").exists():
            return print(f"{HERE}: здесь нет SoulKITx")
    if words == ("now",):  # while nobody is awake there
        return now()
    if len(words) == 2 and words[0] == "branch" and words[1] in (STABLE, LATEST):
        choose(words[1])
    elif len(words) == 2 and words[0] == "auto" and words[1] in ("on", "off"):
        auto(words[1] == "on")
    elif words:
        return print(__doc__)
    try:
        v, plan = compared(), look()
        print("\n".join(f"{n}: {x}" for n, x in rows(v)))
        print("\n".join([f"новых или изменённых файлов: {len(plan['write'])}, лишних: {len(plan['gone'])}", *plan["news"]]) if plan else "обновлять нечего")
    except Stuck as e:
        print(e)


def rows(v):
    """The versions for the board: [(name, value)]."""
    own = "своя сборка"
    return [("SoulKITx", v["used"] or own), ("Стабильная", (v["stable"] or "ещё нет") + (" ←" if v["branch"] == STABLE else "")), ("Разработка", v["latest"] + (" ←" if v["branch"] == LATEST else ""))]


if __name__ == "__main__":
    main(*sys.argv[1:])
