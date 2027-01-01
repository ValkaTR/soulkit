"""renew.py: the newest code comes, and nothing of one's own is lost. With small repositories on this disk, without GitHub."""
import standin
import json, os, pathlib, subprocess, sys, tempfile, types, queue
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import caretaker, live, renew as R

T = pathlib.Path(tempfile.mkdtemp()); os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL="/dev/null")
hub, HERE = T / "hub", None
def g(*a, at=hub): return subprocess.run(["git", "-C", str(at), *a], check=True, capture_output=True, text=True).stdout.strip()
def put(at, **files):
    for n, t in files.items():
        f = at / n.replace("__", "/").replace("_py", ".py").replace("_json", ".json").replace("_md", ".md"); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t if isinstance(t, str) else json.dumps(t, ensure_ascii=False, indent=2) + "\n")
def publish(name, **files): put(hub, **files); g("add", "-A"); g("commit", "-qm", name)
hub.mkdir(); g("init", "-q", "-b", "main")
publish("one", a_py="a = 1\n", b_py="b = 1\n", old_py="old = 1\n", config_json={"voice": True, "chat": "auto", "deep": {"x": 1, "y": 1}}, characters__p__soul_md="You are P.\n", world__w_md="w1\n")
R.URL, R.CACHE = str(hub), T / "cache/engine.git"
def folder(name, git_=True):
    d = T / name; subprocess.run(["git", "clone", "-q", str(hub), str(d)], check=True)
    if not git_: subprocess.run(["rm", "-rf", str(d / ".git")], check=True)
    return d
mine, plain, dirty, dev = folder("mine"), folder("plain", False), folder("dirty"), T / "dev"; g("worktree", "add", "-q", "--detach", str(dev))
said = []; say = lambda t: said.append(t)
R.HERE = mine; assert R.clone() and R.look() is None and R.now(say) is False and "самая новая" in said[-1]
# somebody has their own settings and has rewritten the character
put(mine, config_json={"voice": False, "chat": "auto", "deep": {"x": 1, "y": 5}, "mine": 7}, characters__p__soul_md="You are Q, mine.\n"); put(mine, talk_md="private\n")
put(plain, config_json={"voice": False}, characters__k__soul_md="K\n", world__w_md="my world\n")
(hub / "old.py").unlink(); publish("two: better", a_py="a = 2\n", new_py="new = 1\n", config_json={"voice": True, "chat": "auto", "web": True, "deep": {"x": 2, "y": 1}}, characters__p__soul_md="You are P, better.\n", world__w_md="w2\n", characters__z__soul_md="Z\n")
p = R.look(); assert set(p["write"]) >= {"a.py", "new.py", "config.json"} and p["gone"] == ["old.py"] and p["kept"] == ["characters/p/soul.md"] and p["news"] == ["two: better"] and (mine / "a.py").read_text() == "a = 1\n", "looking changes nothing"
assert R.now(say) and (mine / "a.py").read_text() == "a = 2\n" and (mine / "new.py").exists() and not (mine / "old.py").exists() and (mine / "characters/p/soul.md").read_text() == "You are Q, mine.\n" and (mine / "talk.md").read_text() == "private\n"
assert json.loads((mine / "config.json").read_text()) == {"voice": False, "chat": "auto", "web": True, "deep": {"x": 2, "y": 5}, "mine": 7}, "own values stay, new ones come"
assert g("rev-parse", "HEAD", at=mine) == g("rev-parse", "HEAD") and R.look() is None and [x for x in (mine / ".update").iterdir() if x.is_dir()][0].joinpath("old.py").exists()
# a plain folder: code only, from the published history
R.HERE = plain; assert not R.clone() and R.now(say) and (plain / "a.py").read_text() == "a = 2\n" and (plain / "new.py").exists() and not (plain / "old.py").exists() and json.loads((plain / "config.json").read_text()) == {"voice": False} and (plain / "world/w.md").read_text() == "my world\n" and not (plain / "characters/z").exists()
assert R.look() is None and R.CACHE.exists()
# own code, or newer than what is published, is never replaced; and then nothing else is either
publish("three", a_py="a = 3\n", b_py="b = 3\n"); put(plain, a_py="a = 99\n"); assert R.now(say) is False and "a.py" in said[-1] and (plain / "b.py").read_text() == "b = 1\n"
R.HERE = dirty; put(dirty, a_py="a = 99\n"); assert R.now(say) is False and "a.py" in said[-1] and (dirty / "b.py").read_text() == "b = 1\n"
put(dirty, a_py="a = 1\n"); assert R.now(say); g("commit", "-qam", "own", "--allow-empty", at=dirty); publish("four", a_py="a = 4\n"); assert R.now(say) is False and "вручную" in said[-1]
# where the code is written, in a second working folder, nothing is ever replaced
R.HERE = dev; assert not R.clone(); put(dev, a_py="a = 1000\n"); assert R.look() is None; put(dev, a_py="a = 1\n"); assert R.now(say) is False and "разработки" in said[-1]
# broken code is not taken; a full disk in the middle leaves everything as it was
R.HERE = mine; publish("five", a_py="a = = 5\n", b_py="b = 5\n"); assert R.now(say) is False and "сломан" in said[-1] and (mine / "a.py").read_text() == "a = 2\n"
publish("six", a_py="a = 6\n"); real, n = os.replace, []
def full(a, b): n.append(b); (_ for _ in ()).throw(OSError("full")) if len(n) == 2 else real(a, b)
R.os = types.SimpleNamespace(**{**vars(os), "replace": full}); assert R.now(say) is False and "как было" in said[-1] and (mine / "a.py").read_text() == "a = 2\n" and (mine / "b.py").read_text() == "b = 1\n"; R.os = os
for i in range(5): (mine / f".update/2000-01-0{i + 1}_00-00-00").mkdir()
assert R.now(say) and (mine / "a.py").read_text() == "a = 6\n" and sum(x.is_dir() for x in (mine / ".update").iterdir()) == R.KEEP
# new parts for Python come first, and without them nothing changes
publish("seven", a_py="a = 7\n"); (hub / "requirements.txt").write_text("x\n"); g("add", "-A"); g("commit", "-qm", "parts"); assert R.now(say) is False and "setup.sh" in said[-1] and (mine / "a.py").read_text() == "a = 6\n"
# two branches: finished versions, or everything
put(hub, a_py="a = 7\n"); (hub / "requirements.txt").unlink(); g("add", "-A"); g("commit", "-qm", "eight"); R.HERE = mine; assert R.now(say); v = R.compared(); assert v["stable"] == "" and v["branch"] == R.LATEST and not v["newer"] and not v["ahead"] and "·" in v["used"]
g("tag", "v1.0"); g("tag", "v2.0-rc1"); old, fresh = folder("old", False), folder("fresh"); R.HERE = old; v = R.compared(); assert v["used"].startswith("v1.0 ·") and v["stable"] == v["latest"] == v["used"] and v["branch"] == R.STABLE and not v["newer"]
publish("words", words_md="only a text\n"); v = R.compared(); assert v["used"].startswith("v1.0 ·") and v["branch"] == R.STABLE and not v["newer"], "the same code, but nobody has moved on"
R.choose(R.LATEST); assert R.compared()["newer"] and R.now(say) and (old / "words.md").exists() and not R.compared()["newer"], "once, and not again and again"; (old / ".update/branch").unlink(); (old / ".update/at").unlink(); (old / "words.md").unlink()
publish("nine", a_py="a = 9\n"); v = R.compared(); assert v["latest"].startswith("v1.0 + 2") and not v["newer"] and v["branch"] == R.STABLE and R.look() is None and (old / "a.py").read_text() == "a = 7\n", "who has a finished version stays with those"
R.HERE = fresh; assert R.compared()["branch"] == R.STABLE and R.look() is None
for d in (old, fresh):
    R.HERE = d; R.choose(R.LATEST); assert R.compared()["newer"].startswith("v1.0 + 2") and R.look()["news"] == ["nine", "words"] and R.now(say) and (d / "a.py").read_text() == "a = 9\n"
    R.choose(R.STABLE); v = R.compared(); assert v["ahead"] and not v["newer"] and R.look() is None and (d / "a.py").read_text() == "a = 9\n", "never back to an older one"
publish("ten", a_py="a = 10\n"); g("tag", "v1.1"); publish("eleven", a_py="a = 11\n")
for d in (old, fresh): R.HERE = d; v = R.compared(); assert v["newer"].startswith("v1.1 ·") and v["latest"].startswith("v1.1 + 1") and R.now(say) and (d / "a.py").read_text() == "a = 10\n" and not R.compared()["newer"] and not R.compared()["ahead"]
R.HERE = old; put(old, a_py="a = 77\n"); assert R.compared()["used"] == "" and R.now(say) is False; put(old, a_py="a = 10\n")
assert not R.auto() and R.auto(True) and R.auto() and not R.auto(False) and not R.auto(); assert R.versions() is None  # the tests never go online by themselves
del os.environ["SOULKIT_OFFLINE"]; R.SEEN["at"] = 0; assert R.versions(wait=30)["stable"].startswith("v1.1"); os.environ["SOULKIT_OFFLINE"] = "1"; assert [n for n, _ in R.rows(R.versions())] == ["SoulKITx", "Стабильная", "Разработка"]
# the mod: only an older one of ours is replaced, in every Resonite
import hashlib; sum_ = lambda b: hashlib.sha256(b).hexdigest(); res = T / "res"; (res / "app/a/rml_mods").mkdir(parents=True); (res / "app/b/rml_mods").mkdir(parents=True); (res / "start.sh").write_text(""); m = [res / f"app/{x}/rml_mods/McpLink.dll" for x in "ab"]; m[0].write_bytes(b"old"); m[1].write_bytes(b"of somebody else")
put(old, characters__k__config_json={"resonite": {"command": f"{res}/start.sh -x"}}); (old / "mcplink").mkdir(); (old / "mcplink/McpLink.dll").write_bytes(b"new"); (old / "mcplink/McpLink.dll.sha256").write_text(sum_(b"new")); real_places = R.places; found = [f for f in R.places() if str(f).startswith(str(T))]; assert sorted(found) == sorted(p.resolve() for p in m)
R.places = lambda: found; R.mods(sum_(b"old"), say); assert m[0].read_bytes() == b"new" and m[1].read_bytes() == b"of somebody else" and "мод" in said[-1]; (old / "mcplink/McpLink.dll").write_bytes(b"broken"); R.mods(sum_(b"new"), say); assert m[0].read_bytes() == b"new" and "повреждён" in said[-1]
# a day without internet: from a folder with the history, or from one file, into a clone and into a plain folder; afterwards GitHub goes on as if nothing had been
publish("offline", a_py="a = 100\n"); bundle = T / "all.bundle"; g("bundle", "create", "-q", str(bundle), "main", "--tags"); URL, R.URL = R.URL, str(T / "nowhere"); off1, off2 = folder("off1"), folder("off2", False); publish("offline 2", a_py="a = 101\n")
for d in (off1, off2): R.HERE = d; R.choose(R.LATEST); put(d, a_py="a = 100\n")
if R.CACHE.exists(): subprocess.run(["rm", "-rf", str(R.CACHE)], check=True)
R.HERE = off2; assert R.now(say) is False and "GitHub" in said[-1]; R.FROM = str(T / "no.bundle"); assert R.now(say) is False and "no.bundle" in said[-1]
R.FROM = str(hub); assert R.now(say) and (off2 / "a.py").read_text() == "a = 101\n" and R.look() is None
g("remote", "set-url", "origin", str(T / "nowhere"), at=off1); R.HERE = off1; R.FROM = str(bundle); assert R.look() is None and (off1 / "a.py").read_text() == "a = 100\n"; publish("offline 3", a_py="a = 102\n"); g("bundle", "create", "-q", str(bundle), "main", "--tags"); assert R.now(say) and (off1 / "a.py").read_text() == "a = 102\n"
R.FROM, R.URL = None, URL; g("remote", "set-url", "origin", str(hub), at=off1); assert R.look() is None; publish("online", a_py="a = 103\n"); assert R.now(say) and (off1 / "a.py").read_text() == "a = 103\n"
# no internet
R.URL = str(T / "nowhere"); R.CACHE = T / "other/engine.git"; R.HERE = plain; assert R.now(say) is False and "GitHub не отвечает" in said[-1] and not R.CACHE.exists()

# the button: she looks first, and only then says good night
L = live.Life.__new__(live.Life); L.mouth, L.events, L.ends, told = None, queue.Queue(), 0, []; L.tell = lambda t, polite=False: told.append(t)
def press(new, there):
    L.ends = 0; R.look, R.waits = (lambda: (_ for _ in ()).throw(new) if isinstance(new, Exception) else new), lambda: there; L.renewal(None); return L.ends, L.events.get_nowait()[2] if L.events.qsize() else None
assert press(None, False) == (0, None) and "нечего" in told[-1] and press({"a": 1}, False) == (live.NEWER, "good night") and press(None, True) == (live.ANEW, "good night") and press(R.Stuck("нет git"), False) == (0, None) and "нет git" in told[-1] and press(R.Stuck("x"), True)[0] == live.ANEW and press(ValueError("x"), False) == (0, None)
assert live.POWER[live.ENGINE_NEW] == "engine new" and live.LABELS[live.ENGINE_NEW] == "Обновить" and caretaker.NEWER == live.NEWER
# asleep, the button works too: with the new code she begins anew
c = caretaker.Caretaker([]); done = []; caretaker.renewed = lambda itself=False: None if itself else done.append(1); c.keeper = types.SimpleNamespace(wants_reboot=None, wants_nap=None, wish="engine new", dream=lambda over: False); caretaker.subprocess = types.SimpleNamespace(Popen=lambda *a, **k: None); caretaker.console = types.SimpleNamespace(remember=lambda: None, restore=lambda: None)
c.wait = lambda: 0; assert c.run() == caretaker.ANEW and done == [1]; c.wait = lambda: caretaker.NEWER; assert c.run() == caretaker.ANEW and done == [1, 1]; c.wait = lambda: caretaker.ANEW; assert c.run() == caretaker.ANEW and len(done) == 2
print("all right")
