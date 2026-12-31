"""«Обновить» beside «Движок» on the board of metrics.py: the newest code from GitHub, without losing anything that is yours.

look() fetches and works out what would change; apply() does it, called by caretaker.py while nobody is awake. Two kinds of folders:
- a clone (git clone …): it follows the branch it was cloned from. What you changed yourself is merged: your settings and characters keep your values and get what is new.
- a plain folder without that (a ZIP, or a copy that somebody sends): the published history lies in ~/.cache/soulkit/engine.git. Only code is renewed there; settings, characters, worlds and papers stay as they are.
Nothing unknown is ever overwritten: code that was never published, so somebody's own or newer, stops the whole update before the first file. What is replaced goes to .update/, the last three times.
New parts for Python (requirements.txt) are installed first. Nothing of yours leaves this PC: it only downloads."""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
URL, BRANCH = "https://github.com/ValkaTR/soulkit.git", "main"
CACHE = pathlib.Path.home() / ".cache/soulkit/engine.git"
PATIENCE, KEEP, BEGUN = 90, 3, time.time()  # seconds for the download; how many times .update/ goes back; when this program began
OURS = re.compile(r"^(?:config\.json|\.gitignore|README[^/]*|claude_rules\.md|radio/README\.md|tests/test_homeworld\.py|(?:characters|world|docs)/.*)$")  # not touched in a plain folder
CODE = re.compile(r"\.(?:py|sh)$")
UPSTREAM = "@{upstream}"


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
            git("fetch", "-q")
            return HERE, git("rev-parse", UPSTREAM).strip()
        if not CACHE.exists():
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=CACHE.parent) as d:
                git("clone", "-q", "--bare", "--single-branch", "-b", BRANCH, URL, f"{d}/engine.git", at=CACHE.parent)
                os.replace(f"{d}/engine.git", CACHE)
        else:
            git("fetch", "-q", URL, f"+refs/heads/{BRANCH}:refs/heads/{BRANCH}", at=CACHE)
        return CACHE, git("rev-parse", f"refs/heads/{BRANCH}", at=CACHE).strip()
    except subprocess.CalledProcessError as e:
        print("обновление:", e.stderr, flush=True)
        raise Stuck("GitHub не отвечает") from None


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
    own = (HERE / ".git").exists() and not mine  # where the code is written: it is newer here than anywhere
    at, new = fetch(mine)
    if mine and git("rev-list", "--count", f"{UPSTREAM}..HEAD").strip() != "0":
        raise Stuck("в этой папке есть свои изменения, записанные в git, их нужно соединить вручную")
    if mine and git("rev-parse", "HEAD").strip() == new:
        return None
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
    news = git("log", "--format=%s", f"HEAD..{new}").splitlines() if mine else []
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
    for d in sorted(x for x in store.iterdir() if x.is_dir())[:-KEEP]:
        shutil.rmtree(d)


def now(say=print):
    """For caretaker.py: everything at once. Returns whether something has changed."""
    try:
        plan = look()
        if not plan:
            say("обновлять нечего: здесь самая новая версия")
            return False
        apply(plan)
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
    return True


if __name__ == "__main__":  # python renew.py: look; python renew.py now: do it, while nobody is awake
    if sys.argv[1:] == ["now"]:
        now()
    else:
        try:
            plan = look()
            print("\n".join([f"новых или изменённых файлов: {len(plan['write'])}, лишних: {len(plan['gone'])}", *plan["news"]]) if plan else "здесь самая новая версия")
        except Stuck as e:
            print(e)
