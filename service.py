"""The character as a service of the user (systemd): awake in the background, also without any window, and with the computer. One service for each folder of SoulKITx.

  ./start.sh                      goes in: to the service if there is one (and starts it if it is off), otherwise the character wakes in this window
  ./start.sh service              how it stands
  ./start.sh service install      sets it up, and from then on the character wakes with the computer
  ./start.sh service remove       takes it away again; the character, the memory and the settings stay
  ./start.sh service start | stop | restart | on | off | log      on, off: whether it starts with the computer
The same in the console: /служба, /служба установить, убрать, запустить, остановить, перезапустить, вкл, выкл.

The service is called as "autostart" in the config of the character says, or soulkit-<name of the folder>. "service_needs" there: other user services that have to run first, like a mind of its own.
It runs in a terminal of its own, see stay.py; Ctrl+C closes only the window, the character stays awake."""
import json, os, pathlib, re, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
UNITS = pathlib.Path(os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config") / "systemd/user"
SWITCH = "/служба", "/сервис", "/service"
NONE = 100  # exit code of enter(): no service here, wake in this window
WORDS = {"": "status", "состояние": "status", "status": "status", "установить": "install", "установи": "install", "install": "install", "убрать": "remove", "убери": "remove", "удалить": "remove", "удали": "remove", "remove": "remove", "uninstall": "remove",
         "запустить": "start", "запусти": "start", "start": "start", "остановить": "stop", "останови": "stop", "stop": "stop", "перезапустить": "restart", "перезапусти": "restart", "заново": "restart", "restart": "restart",
         "вкл": "on", "on": "on", "выкл": "off", "off": "off", "журнал": "log", "log": "log"}
UNIT = """# Made by SoulKITx (./start.sh service install). To take it away: ./start.sh service remove
[Unit]
Description=SoulKITx: {name}, awake in a terminal of their own. To look into it: ./start.sh
{needs}# never give up, however often it fails
StartLimitIntervalSec=0
[Service]
WorkingDirectory={here}
Environment=PYTHONUNBUFFERED=1 DISPLAY={display} LANG={lang}
ExecStart={python} {stay} serve {at} {python} {caretaker} --who {who}
Restart=on-failure
RestartSec=10
# stopped before the character was quite awake
SuccessExitStatus=241
# good night: the character alone is told, and has time to write the diary
KillMode=mixed
TimeoutStopSec=240
[Install]
WantedBy=default.target
"""


def ctl(*what, limit=60):
    try:
        return subprocess.run(["systemctl", "--user", *what], capture_output=True, text=True, timeout=limit, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(what, 1, "", "systemd не отвечает: " + repr(e)[:100])


def called(cfg):
    if name := (cfg or {}).get("autostart"):
        return name
    part = re.sub(r"[^A-Za-z0-9_-]+", "-", HERE.name).strip("-").lower() or "character"
    return part if part.startswith("soulkit") else f"soulkit-{part}"


def quoted(x):
    """A path as systemd wants it."""
    return '"' + str(x).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'


class Service:
    def __init__(self, cfg, who):
        self.cfg, self.who, self.name = cfg, who, called(cfg)
        self.file = UNITS / f"{self.name}.service"

    def text(self):
        try:
            return self.file.read_text()
        except OSError:
            return ""

    def there(self):
        """Set up, and for this folder: a copy of SoulKITx beside it must not walk into the other one's service."""
        m = re.search(r"(?m)^WorkingDirectory=(.+)$", self.text())
        try:
            return bool(m) and pathlib.Path(self.plain(m[1])).resolve() == HERE
        except OSError:
            return False

    @staticmethod
    def plain(x):
        return x.strip().strip('"').replace("%h", str(pathlib.Path.home())).replace("%%", "%")

    def at(self):
        """The door to its terminal."""
        m = re.search(r'(?m)^ExecStart=.*? serve ("(?:[^"\\]|\\.)*"|\S+)', self.text())
        return pathlib.Path(self.plain(m[1])) if m else self.door()

    def door(self):
        own = HERE / ".terminal"
        return own if len(str(own).encode()) < 100 else pathlib.Path(f"/run/user/{os.getuid()}/{self.name}.terminal")  # a socket may not have a longer path

    def runs(self):
        return ctl("-q", "is-active", self.name).returncode == 0

    def enabled(self):
        return ctl("-q", "is-enabled", self.name).returncode == 0

    def inside(self):
        """This very program is the service."""
        return "STAY" in os.environ

    def install(self):
        if self.text() and not self.there():
            return f"служба {self.name} уже есть, но для другой папки: {self.file}. Не трогаю её"
        needs = [n if "." in n else n + ".service" for n in (self.cfg or {}).get("service_needs", ())]
        import character
        try:
            name = character.Character(self.who).get("latin") or self.who
        except (OSError, ValueError, KeyError):
            name = self.who
        new = UNIT.format(name=re.sub(r"[^\w .-]", "", name), who=self.who, needs="".join(f"{k}={' '.join(needs)}\n" for k in ("Wants", "After") if needs), here=str(HERE).replace("%", "%%"), display=d if re.fullmatch(r":\d+(?:\.\d+)?", d := os.environ.get("DISPLAY", "")) else ":0", lang=os.environ.get("LANG") or "C.UTF-8",
                          python=quoted(HERE / ".venv/bin/python"), stay=quoted(HERE / "stay.py"), caretaker=quoted(HERE / "caretaker.py"), at=quoted(self.door()))
        UNITS.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_name(self.file.name + ".new")
        tmp.write_text(new)
        os.replace(tmp, self.file)
        p = ctl("daemon-reload")
        p = p if p.returncode else ctl("enable", self.name)
        return f"не вышло: {p.stderr.strip()[:200]}" if p.returncode else f"установлена, называется {self.name}. Проснётся вместе с компьютером, когда ты войдёшь в систему; " + self.now()

    def now(self):
        return "сейчас работает. Открыть консоль: ./start.sh" if self.runs() else "сейчас не работает. ./start.sh запустит её и откроет консоль"

    def do(self, what):
        """One order. Returns what to say."""
        if what == "install":
            return self.install()
        if not self.there():
            return (f"служба {self.name} есть, но для другой папки: {self.file}" if self.text() else "не установлена, персонаж живёт, пока открыто окно. Установить: /служба установить, или ./start.sh service install")
        if what == "remove":
            runs = self.runs()
            ctl("disable", self.name)
            if runs and not self.inside():
                ctl("stop", self.name, limit=300)
            self.file.unlink(missing_ok=True)
            ctl("daemon-reload")
            ctl("reset-failed", self.name)
            return "убрана: сама больше не запустится. Персонаж, память и настройки на месте" + (". Пока не уложишь спать, всё работает как сейчас" if runs and self.inside() else "")
        if what in ("on", "off"):
            p = ctl("enable" if what == "on" else "disable", self.name)
            return f"не вышло: {p.stderr.strip()[:200]}" if p.returncode else "теперь просыпается вместе с компьютером" if what == "on" else "вместе с компьютером больше не просыпается, только по ./start.sh"
        if what in ("start", "stop", "restart"):
            if what == "start" and self.runs():
                return self.now()
            if what != "stop" and not self.runs() and busy():
                return "персонаж сейчас не спит в обычном окне. Закрой его там (Ctrl+C), потом запусти ./start.sh"
            if self.inside():  # it ends this program, too: nobody may wait for it
                p = ctl("--no-block", what, self.name)
                return p.stderr.strip()[:200] or ("сначала дневник, потом сон" if what == "stop" else "сначала дневник, потом проснусь заново")
            ctl("reset-failed", self.name)
            p = ctl(what, self.name, limit=300)
            return f"не вышло: {p.stderr.strip()[:200]}" if p.returncode else "остановлена, дневник записан" if what == "stop" else self.now()
        if what == "log":
            return subprocess.run(["journalctl", "--user", "-u", self.name, "-n", "40", "--no-pager", "-o", "cat"], capture_output=True, text=True).stdout.strip() or "журнал пуст"
        return f"{self.name}: {self.now()}. Вместе с компьютером {'просыпается' if self.enabled() else 'не просыпается'}"


def busy():
    """Somebody in this folder is awake already."""
    import character
    lock = character.lock()
    if lock:
        lock.close()
    return not lock


def mine(who=None):
    import character
    me = character.choose(who)
    if me.get("self_of"):
        me = character.choose(me.get("self_of"))
    return Service(character.settings(me.home), me.id), me


def typed(cfg, who, rest):
    """The console: /служба ..."""
    what = WORDS.get(rest.strip().casefold())
    if not what:
        return "не понимаю. Можно: /служба установить, убрать, запустить, остановить, перезапустить, вкл, выкл, журнал"
    s = Service(cfg, who)
    said = s.do(what)
    if what in ("install", "start") and s.there() and not s.inside():
        said = f"установлена, называется {s.name}" if what == "install" and said.startswith("установлена") else said
        if what == "install":
            said += ". Сейчас персонаж живёт в этом окне. Чтобы переехать в службу: Ctrl+C, потом ./start.sh"
    return said


def enter():
    """./start.sh without options. Returns the exit code, NONE if there is no service here."""
    try:
        s, me = mine()
    except (OSError, ValueError, KeyError):
        return NONE  # live.py explains what is wrong
    if not s.there():
        return NONE
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("служба:", s.do("start"))
        return 0
    if not s.runs():
        if busy():
            print("Персонаж уже не спит в другом окне, а не в службе. Закрой то окно, потом запусти ./start.sh ещё раз.")
            return 1
        print("Служба выключена. Запускаю, это около минуты...", flush=True)
        ctl("reset-failed", s.name)
        if (p := ctl("start", s.name, limit=300)).returncode:
            print("Не вышло:", p.stderr.strip()[:300])
            return 1
    elif s.cfg.get("body") == "user":
        import keeper
        if keeper.state(me.home).get("asleep"):
            print("Персонаж спит. Бужу, это около минуты...", flush=True)
            keeper.order(me.home, "wake")
    for _ in range(60):
        if s.at().is_socket():
            break
        time.sleep(.5)
    else:
        print("Служба не открыла свой терминал. Её последние слова:\n" + s.do("log"))
        return 1
    import stay
    return stay.look(s.at()) or 0


def update():
    """./update.sh: the newest engine. A service sleeps meanwhile, and only if there is something new."""
    import renew
    s, _ = mine()
    try:
        plan = renew.look()
    except renew.Stuck as e:
        print("не обновить:", e)
        return 1
    if not plan:
        print("обновлять нечего: здесь самая новая версия")
        return 0
    runs = s.there() and s.runs()
    if not runs and busy():
        print("Есть новая версия, но персонаж сейчас не спит в обычном окне. Закрой его там (Ctrl+C) и повтори, или скажи ему: «обнови движок».")
        return 1
    if runs:
        print("Есть новая версия. Персонаж дописывает дневник и ложится спать, это может занять минуту...", flush=True)
        print("служба:", s.do("stop"), flush=True)
        if s.runs() or busy():
            print("Он ещё не спит, поэтому ничего не менял. Попробуй чуть позже.")
            return 1
    try:
        done = renew.now()
    finally:
        if runs:  # awake again in any case
            print("служба:", s.do("start"), flush=True)
    return 0 if done else 1


def switch(on):
    """./service_on.sh: the character is awake now and after every start of the computer. ./service_off.sh: neither, but everything stays."""
    s, _ = mine()
    if on and not s.there():
        print("служба:", s.do("install"))
        if not s.there():
            return 1
    elif not on and not s.there():
        print("служба:", s.do("status"))
        return 0
    print("служба:", s.do("on" if on else "off"))
    runs = s.runs()
    if on and not runs:
        print("Бужу, это около минуты...", flush=True)
    elif not on and runs:
        print("Персонаж дописывает дневник и ложится спать, это может занять минуту...", flush=True)
    if on != runs:
        print("служба:", s.do("start" if on else "stop"))
    return 0 if s.runs() == on else 1


def main(*words):
    if words in (("switch", "on"), ("switch", "off")):
        return switch(words[1] == "on")
    if words == ("update",):
        return update()
    if words == ("enter",):
        return enter()
    what = WORDS.get(" ".join(words).casefold())
    if not what:
        print(__doc__)
        return 1
    print("служба:", mine()[0].do(what))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
