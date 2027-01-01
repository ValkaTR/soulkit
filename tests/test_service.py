"""service.py: the character as a service of the user. systemd is played here, nothing of this computer is touched."""
import standin
import os, pathlib, subprocess, sys, tempfile, types
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import service
os.environ.pop("STAY", None); os.environ["DISPLAY"] = "localhost:10.0"; os.environ["LANG"] = "ru_RU.UTF-8"
T = pathlib.Path(tempfile.mkdtemp()); service.UNITS = T / "units"
asked, on, up = [], set(), set()
def ctl(*w, limit=60):
    w = [x for x in w if x != "--no-block"]; asked.append(w); bad = False
    if w[0] == "-q": bad = w[2] not in (up if w[1] == "is-active" else on)
    elif w[0] == "enable": on.add(w[1])
    elif w[0] == "disable": on.discard(w[1])
    elif w[0] in ("start", "restart"): up.add(w[1])
    elif w[0] == "stop": up.discard(w[1])
    return subprocess.CompletedProcess(w, int(bad), "", "")
service.ctl = ctl; busy = [False]; service.busy = lambda: busy[0]

service.HERE = T / "Моя мышь 100%"; service.HERE.mkdir(); assert service.called({}) == "soulkit-100" and service.called({"autostart": "x"}) == "x"
service.HERE = T / "soulkit"; assert service.called({}) == "soulkit"; service.HERE = T / "Моя мышь 100%"
S = service.Service({"service_needs": ["own-mind"]}, "_template"); assert not S.there() and "не установлена" in S.do("status") and "не установлена" in S.do("remove") and not asked
assert S.do("install").startswith("установлена, называется soulkit-100") and S.there() and "soulkit-100" in on and not up
t = S.file.read_text(); assert "Wants=own-mind.service\nAfter=own-mind.service\n" in t and "DISPLAY=:0 " in t and "100%%" in t and "--who _template" in t and S.at() == S.door(), t
if subprocess.run(["which", "systemd-analyze"], capture_output=True).returncode == 0:  # the real one reads it, and the folder with a space, Cyrillic and a percent sign
    said = subprocess.run(["systemd-analyze", "--user", "verify", str(S.file)], capture_output=True, text=True).stderr; assert not [l for l in said.split("\n") if "soulkit-100" in l and "not executable" not in l and "own-mind" not in l], said
assert "не просыпается" in S.do("off") and not on and "просыпается вместе" in S.do("on") and "сейчас не работает" in S.do("status")
assert "сейчас работает" in S.do("start") and up; n = len(asked); S.do("start"); assert ["start", "soulkit-100"] not in asked[n:], "it runs already"
assert "остановлена" in S.do("stop") and not up; busy[0] = True; assert "в обычном окне" in S.do("start") and not up; busy[0] = False
# another folder with the same name for its service: hands off
here, service.HERE = service.HERE, T / "другая"; O = service.Service({"autostart": "soulkit-100"}, "_template"); assert not O.there() and "другой папки" in O.do("stop") and "другой папки" in O.do("install") and S.file.read_text() == t; service.HERE = here
# from its own console
S.do("start"); os.environ["STAY"] = "1"; assert "дневник" in S.do("restart") and "Пока не уложишь" in S.do("remove") and up and not S.file.exists(); os.environ.pop("STAY"); up.clear()
cfg = {"autostart": "soulkit-100"}; assert "не понимаю" in service.typed(cfg, "_template", "спляши") and "Ctrl+C" in service.typed(cfg, "_template", "Установить") and "soulkit-100" in service.typed(cfg, "_template", ""); up.add("soulkit-100")
assert S.do("remove").startswith("убрана") and not up and not on and not S.file.exists()
# a door whose path would be too long for a socket
service.HERE = T / ("длинно" * 12); assert str(S.door()).startswith("/run/user/")
# start.sh: with a service its console, without one a window; start.sh itself is only read
sh = (ROOT / "start.sh").read_text(); assert 'service.py enter' in sh and "100" in sh and sh.index("service.py enter") < sh.index("exec .venv/bin/python -u caretaker.py"); assert subprocess.run(["bash", "-n", str(ROOT / "start.sh")]).returncode == 0
# ./update.sh: the service sleeps only if there is something new, and wakes again whatever happens
import renew
did, runs = [], [True]; plan = [None]
me = types.SimpleNamespace(there=lambda: True, runs=lambda: runs[0], do=lambda w: (did.append(w), runs.__setitem__(0, w == "start"), w)[-1])
service.mine = lambda who=None: (me, None); renew.look = lambda: plan[0]; renew.now = lambda: did.append("new") or True
assert service.main("update") == 0 and not did; plan[0] = {"write": {}}; assert service.main("update") == 0 and did == ["stop", "new", "start"]
did.clear(); renew.now = lambda: 1 / 0
try: service.update(); raise SystemExit("?")
except ZeroDivisionError: assert did == ["stop", "start"]
did.clear(); runs[0] = False; busy[0] = True; assert service.update() == 1 and not did; busy[0] = False; renew.now = lambda: did.append("new") or True; assert service.update() == 0 and did == ["new"]
# ./service_on.sh, ./service_off.sh: now and with the computer, both at once
did, has, runs, busy[0] = [], [False], [False], False
def order(w):
    did.append(w)
    if w == "install": has[0] = True
    if w == "start" and not busy[0]: runs[0] = True
    if w == "stop": runs[0] = False
    return w
me.there, me.runs, me.do = lambda: has[0], lambda: runs[0], order
assert service.main("switch", "off") == 0 and did == ["status"]; did.clear(); assert service.main("switch", "on") == 0 and did == ["install", "on", "start"] and runs[0]
did.clear(); assert service.main("switch", "on") == 0 and did == ["on"]; did.clear(); assert service.main("switch", "off") == 0 and did == ["off", "stop"] and not runs[0] and has[0]
did.clear(); busy[0] = True; assert service.main("switch", "on") == 1, "awake in a window"; busy[0] = False
for f in ("service_on.sh", "service_off.sh"): assert subprocess.run(["bash", "-n", str(ROOT / f)]).returncode == 0 and os.access(ROOT / f, os.X_OK)
def stuck(): raise renew.Stuck("свой код")
renew.look = stuck; assert service.update() == 1
assert subprocess.run(["bash", "-n", str(ROOT / "update.sh")]).returncode == 0 and os.access(ROOT / "update.sh", os.X_OK)
service.mine = lambda who=None: (types.SimpleNamespace(there=lambda: False), None); assert service.enter() == service.NONE
print("SERVICE OK")
