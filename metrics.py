"""How the computer is that she runs on: processor, memory, graphics card, disks, network, temperatures. The button «Метрики» shows it on a board beside her panel, and again hides it. Asked about it, she knows the numbers.
Between questions she feels it like a body: Vitals looks every half minute, feeling() is the one line about it in every answer, and complaint() is what she says by herself when it has been bad for a while.
It only reads what the system tells everybody, with the names of processor, card and system; the name of the computer and its address are never shown."""
import collections, os, pathlib, platform, re, shutil, subprocess, threading, time

import character, models, panels, renew

BUTTON = "Метрики"
SWITCH = "/метрики", "/metrics"  # typed in the console
LARGE = 2.04  # beside a body: 1.3 m wide and 2.7 m high, next to her message; ValkaTR has drawn it out like this
ROWS, ABOVE, EVERY = 19, 7, 2  # lines there is room for; so many of them above the numbers; seconds between two looks
FINE, HIGH, BAD = "3fae7a", "e0a030", "d8403a"
HOT = {"cpu": 85, "gpu": 84, "disk": 70}  # degrees from which on it is written in red
ABOUT = re.compile(r"операционн\w+ систем|\bядр[оа] (?:линукс|linux|систем)|linux|линукс|\bkernel|operating system|температур|перегре|процессор|видеокарт|видеопамят|оператив|\bпамят[иь]\b.{0,20}(?:занят|свобод|остал)|\bдиск|нагру[зж]|метрик|temperature|overheat|\bcpu\b|\bgpu\b|\bv?ram\b|\bdisk|metrics", re.I)
FEELS = re.compile(r"\b(?:тебе|тебя|ты)\b.{0,25}(?:жарк|душно|холодно|тепло|устал|грее|нагрел|тяжело)|как(?:ое|ой)?\b.{0,12}(?:самочувстви|себя чувству)|(?:на|в) каком (?:компьютере|железе)|тво[йеё]\w* (?:компьютер|желез)|\bare you\b.{0,15}(?:hot|warm|cold|tired|overheat)|how do you feel|(?:what|which|your) (?:computer|hardware)", re.I)
LOOK, STAYS, SILENCE = 30, 4, 3600  # seconds between two looks; so many looks in a row have to be bad; so long she does not complain again
ALARM = {"cpu": 92, "gpu": 88, "disk": 75}  # degrees she complains about
HWMON = pathlib.Path("/sys/class/hwmon")
gb = lambda n: f"{n / 2 ** 30:.0f}" if n >= 100 * 2 ** 30 else f"{n / 2 ** 30:.1f}".replace(".", ",")


def read(file):
    try:
        return pathlib.Path(file).read_text().strip()
    except OSError:
        return ""


def degrees():
    """{"cpu": 71.0, "disk": 56.0}: the warmest that is known of each."""
    out = {}
    for h in HWMON.glob("hwmon*"):
        what = {"coretemp": "cpu", "k10temp": "cpu", "zenpower": "cpu", "nvme": "disk", "drivetemp": "disk"}.get(read(h / "name"))
        for f in h.glob("temp*_input") if what else ():
            if re.fullmatch(r"\d+", t := read(f)) and 0 < int(t) < 150000 and (what != "disk" or read(str(f).replace("_input", "_label")) in ("", "Composite")):
                out[what] = max(out.get(what, 0), int(t) / 1000)
    return out


def ago(s):
    d, h, m = int(s // 86400), int(s % 86400 // 3600), int(s % 3600 // 60)
    return f"{d} д {h} ч" if d else f"{h} ч {m} мин" if h else f"{m} мин"


def parts():
    """(processor, system with its kernel), as short as people call them: «i7-7700K», «Arch Linux · ядро 7.3.11»."""
    cpu = (re.findall(r"^model name\s*:\s*(.+)$", read("/proc/cpuinfo"), re.M) or [platform.machine()])[0]
    cpu = re.sub(r"\((?:R|TM)\)|\b(?:Intel|AMD|Core|CPU|Processor)\b|\b\d+-Core\b|@.*|with .*", " ", cpu, flags=re.I)
    name = re.search(r'^PRETTY_NAME="?([^"\n]+)', read("/etc/os-release"), re.M)
    return " ".join(cpu.split()), f"{name[1] if name else platform.system()} · ядро {platform.release()}"


class Reader:
    def __init__(self, cfg=None):
        self.unit = ((cfg or {}).get("resonite") or {}).get("service")
        self.before = None
        self.cpu, self.system = parts()
        self.gpu = ""

    def counts(self):
        cpu = [int(x) for x in read("/proc/stat").split("\n")[0].split()[1:9]]
        net = [0, 0]
        for l in read("/proc/net/dev").splitlines()[2:]:
            name, _, rest = l.partition(":")
            if not re.match(r"\s*(?:lo|docker|veth|br-|virbr|tun|wg)", name):
                net = [net[0] + int(rest.split()[0]), net[1] + int(rest.split()[8])]
        return time.time(), sum(cpu) - cpu[3] - cpu[4], sum(cpu), *net

    def card(self):
        """[load %, degrees, watts, fan %, used MiB, all MiB], None where the card does not tell; or None."""
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu,power.draw,fan.speed,memory.used,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError):
            return None
        num = lambda x: float(x) if re.fullmatch(r"\s*[\d.]+\s*", x) else None
        name, *rest = out.split("\n")[0].split(",")
        self.gpu = re.sub(r"\b(?:NVIDIA|GeForce)\s*", "", name).strip()
        got = [num(x) for x in rest]
        return got if len(got) == 6 and got[5] else None

    def read(self):
        """[(name, value, how full from 0 to 1 or None, whether that is bad)]. The first time nothing is known yet about load and network."""
        now, was, t, out = self.counts(), self.before, degrees(), []
        self.before = now
        load = (now[1] - was[1]) / max(1, now[2] - was[2]) if was else 0.0
        hot = lambda what, d: d is not None and d >= HOT[what]
        warm = lambda what: f" · {t[what]:.0f} °C" if what in t else ""
        out.append(("Система", self.system, None, False))
        out.append(("Процессор", f"{self.cpu} · {load:.0%}{warm('cpu')}", load, hot("cpu", t.get("cpu"))))
        mem = {k: int(v.split()[0]) * 1024 for k, _, v in (l.partition(":") for l in read("/proc/meminfo").splitlines())}
        used = mem["MemTotal"] - mem["MemAvailable"]
        out.append(("Память", f"{gb(used)} из {gb(mem['MemTotal'])} ГБ", used / mem["MemTotal"], used / mem["MemTotal"] > .92))
        if swap := mem.get("SwapTotal"):
            gone = swap - mem["SwapFree"]
            out.append(("Подкачка", f"{gb(gone)} из {gb(swap)} ГБ", gone / swap, gone / swap > .8 and used / mem["MemTotal"] > .85))
        if c := self.card():
            out.append(("Видеокарта", " · ".join(x for x in (self.gpu, f"{c[0]:.0f}%" if c[0] is not None else "", f"{c[1]:.0f} °C" if c[1] is not None else "", f"{c[2]:.0f} Вт" if c[2] is not None else "") if x), (c[0] or 0) / 100, hot("gpu", c[1])))
            out.append(("Видеопамять", f"{gb(c[4] * 2 ** 20)} из {gb(c[5] * 2 ** 20)} ГБ", c[4] / c[5], c[4] / c[5] > .97))
        seen = set()
        for name, where in (("Диск", "/"), ("Диск, дом", pathlib.Path.home())):
            d, dev = shutil.disk_usage(where), os.stat(where).st_dev
            if dev not in seen:
                seen.add(dev)
                full = d.used / (d.used + d.free)
                out.append((name, f"свободно {gb(d.free)} из {gb(d.total)} ГБ" + (warm("disk") if len(seen) == 1 else ""), full, full > .93 or len(seen) == 1 and hot("disk", t.get("disk"))))
        if was:
            s = max(.1, now[0] - was[0])
            out.append(("Сеть", f"↓ {(now[3] - was[3]) * 8 / s / 1e6:.1f}  ↑ {(now[4] - was[4]) * 8 / s / 1e6:.1f} Мбит/с".replace(".", ","), None, False))
        if self.unit:
            import keeper
            at, mb = keeper.since(self.unit), keeper.held(self.unit)
            if at and mb is not None:
                out.append(("Resonite", f"{gb(mb * 2 ** 20)} ГБ · работает {ago(time.time() - at)}", None, False))
        out.append(("Включён", ago(float(read("/proc/uptime").split()[0])), None, False))
        return out[:ROWS - ABOVE]


def board(reader):
    """What stands on the board: which SoulKITx this is and which there are, the models she uses, then the computer."""
    v = renew.versions()
    try:
        with_ = models.used(character.settings(character.me.home))
    except Exception as e:  # the numbers are there without them
        with_ = []
        print("метрики, модели:", repr(e)[:200], flush=True)
    return [(n, x, None, False) for n, x in [*(renew.rows(v) if v else [("SoulKITx", "смотрю на GitHub...")]), *with_]] + reader.read()


class Vitals(threading.Thread):
    """How her computer has been in the last two minutes, in numbers alone: both of her languages use the same one."""

    def __init__(self, cfg=None):
        super().__init__(daemon=True)
        self.reader, self.last = Reader(cfg), collections.deque(maxlen=STAYS)
        self.since, self.said = time.time(), 0  # when she woke; when she complained last

    def measure(self):
        was, now, t = self.reader.before, self.reader.counts(), degrees()
        self.reader.before = now
        mem = {k: int(v.split()[0]) for k, _, v in (l.partition(":") for l in read("/proc/meminfo").splitlines())}
        card = self.reader.card() or [None] * 6
        d = shutil.disk_usage(pathlib.Path.home())
        return {"cpu": t.get("cpu"), "gpu": card[1], "disk": t.get("disk"), "load": (now[1] - was[1]) / max(1, now[2] - was[2]) if was else 0, "memory": 1 - mem["MemAvailable"] / mem["MemTotal"], "space": d.free / 2 ** 30}

    def run(self):
        while True:
            try:
                self.last.append(self.measure())
            except Exception as e:  # no numbers, no feeling
                self.last.clear()
                print("метрики:", repr(e)[:200], flush=True)
            time.sleep(LOOK if len(self.last) > 1 else 2)

    def steady(self, what):
        """The middle one of the last looks: a short peak is nothing she feels."""
        got = sorted(x[what] for x in list(self.last) if x[what] is not None)
        return got[len(got) // 2] if got else None

    def trouble(self):
        """(what, how much) that has been bad all the time, or None."""
        all_ = list(self.last)
        if len(all_) < STAYS or time.time() - self.said < SILENCE:
            return None
        for what, limit in ALARM.items():
            if all(x[what] is not None and x[what] >= limit for x in all_):
                return what, self.steady(what)
        if all(x["memory"] > .96 for x in all_):
            return "memory", 100 * self.steady("memory")
        return ("space", self.steady("space")) if all(x["space"] < 3 for x in all_) else None


def feeling(v):
    """One line for her prompt, or "" as long as nothing is known."""
    if not v or not v.last:
        return ""
    heat = max((v.steady(k) / HOT[k] for k in HOT if v.steady(k) is not None), default=0)
    out = ["тебе очень жарко" if heat >= 1 else "тебе жарковато" if heat > .88 else "тебе тепло" if heat > .6 else "тебе прохладно"] if heat else []
    out.append("в голове тесно, памяти почти не осталось" if v.steady("memory") > .93 else "дышится тяжело, работы очень много" if v.steady("load") > .85 else "дышится легко")
    return f"Твоё тело это компьютер, и ты его чувствуешь: {', '.join(out)}, не спишь уже {ago(time.time() - v.since)}. Спросят о самочувствии, скажи своими словами и правду; сейчас это не тема, сам разговор об этом не заводи и чисел не выдумывай.\n"


def complaint(what, much):
    """What she says by herself."""
    return {"cpu": f"Мне очень жарко! Процессор уже {much:.0f} °C. Посмотришь, что с охлаждением?", "gpu": f"Мне очень жарко! Видеокарта уже {much:.0f} °C. Посмотришь, что с охлаждением?", "disk": f"Мой диск перегрелся: {much:.0f} °C. Посмотришь, что с охлаждением?",
            "memory": f"Мне тесно: память занята на {much:.0f}%. Может, закрыть что-нибудь лишнее?", "space": f"У меня почти кончилось место на диске, осталось {much:.1f} ГБ. Скоро мне некуда будет записывать дневник."}[what]


def note(text, cfg):
    """For her answer, when somebody asks how her computer is."""
    if not (ABOUT.search(text) or FEELS.search(text)):
        return ""
    r = Reader(cfg)
    r.read()
    time.sleep(.3)
    return "Компьютер, на котором ты работаешь, прямо сейчас: " + "; ".join(f"{n.lower() if n != 'Resonite' else n}: {v}{' (это слишком много)' if bad else ''}" for n, v, _, bad in r.read()) + ".\n"


def build(slot, canvas, backing, text, col, rect, add, own, buttons, name=""):
    """The board, hidden at first. The functions are those of live.build(). own: whether she has a body that it stands beside. buttons: [(title, [(id, words)])], one row each below the numbers; they have to be held, and fill up meanwhile."""
    low = 74 + 108 * len(buttons) if buttons else 0
    high = 80 + 62 * ROWS + low
    slot("metrics", panels.names(name)[2], "side" if own else "face", (-2.25, 1.58, -1.01) if own else (-.95, .1, -.06), (LARGE if own else 1,) * 3, -44 if own else 0)
    bg = canvas("metrics_c", "Metrics", (0, 0, 0), 900, high, -600, "metrics")
    backing("metrics_c", 900, high)
    add("metrics", "metrics_grab", "Grabbable", Scalable=True, ReparentOnRelease=False)  # by itself, without her, see panels.py
    for i in range(ROWS):
        y1 = 1 - (40 + 62 * i) / high
        y0 = y1 - 56 / high
        for part, x0, x1, ink, side in (("n", .02, .27, "ffb45a", "Left"), ("v", .24, .98, "fff2e0", "Right")):
            rect(f"m{i}_{part}_a", "Cell", bg, x0, y0 + 10 / high, x1, y1)
            text(f"m{i}_{part}", f"m{i}_{part}_a", "", col(ink), 36, align=side)
        rect(f"m{i}_t", "Track", bg, .04, y0 + 2 / high, .96, y0 + 9 / high)
        add(f"m{i}_t", f"m{i}_ti", "FrooxEngine.UIX.Image", Tint=col("2a3580"))
        rect(f"m{i}_f", "Fill", f"m{i}_t", 0, 0, .001, 1)
        add(f"m{i}_f", f"m{i}_fi", "FrooxEngine.UIX.Image", Tint=col(FINE))
    if buttons:
        rect("holds_a", "Hint", bg, .26, (low - 48) / high, .96, (low - 4) / high)
        text("holds", "holds_a", "нажать и держать 3 секунды", col("9aa4d8"), 30)
    for row, (title, those) in enumerate(buttons):
        y1 = low - 54 - 108 * row
        rect(f"p{row}_a", "Cell", bg, .02, (y1 - 94) / high, .25, y1 / high)
        text(f"p{row}", f"p{row}_a", title, col("ffb45a"), 36, align="Left")
        for k, (v, words) in enumerate(those):
            w = .72 / len(those)
            rect(f"k{v}", f"{title}: {words}", bg, .26 + k * w, (y1 - 94) / high, .26 + (k + 1) * w - .02, y1 / high)
            add(f"k{v}", f"k{v}_i", "FrooxEngine.UIX.Image", Tint=col("3a4690"))
            add(f"k{v}", f"k{v}_b", "FrooxEngine.UIX.Button")
            rect(f"k{v}_f", "Fill", f"k{v}", 0, 0, 0, 1)
            add(f"k{v}_f", f"k{v}_fi", "FrooxEngine.UIX.Image", Tint=col("d2641c"))
            text(f"k{v}_t", f"k{v}", words, col("ffffff"), 38)


class View:
    """The numbers on the board, new every two seconds while it is shown."""

    def __init__(self, w, ids, cfg):
        self.w, self.ids, self.reader, self.shown, self.last = w, ids, Reader(cfg), False, {}
        self.turn = threading.Lock()

    def toggle(self, on=None):
        """Returns whether it is shown now."""
        with self.turn:
            on = not self.shown if on is None else on
            if on != self.shown:
                self.shown = on
                if on:
                    self.paint()
                    threading.Thread(target=self.run, daemon=True).start()
                self.w.call("update_slot", id=self.ids["metrics"], active=on)
                if not on:
                    panels.home(self.w, self.ids, ("metrics",))
            return self.shown

    def run(self):
        while self.shown:
            time.sleep(EVERY)
            try:
                if self.shown:
                    self.paint()
            except Exception as e:  # the world is gone, or something cannot be read: her panel is another matter
                self.shown = False
                return print("метрики:", repr(e)[:200], flush=True)

    def paint(self):
        rows, ops = board(self.reader), []
        tint = lambda h: {"baseColor": {**{c: int(h[i:i + 2], 16) / 255 for c, i in (("r", 0), ("g", 2), ("b", 4))}, "a": 1.0}, "profile": "sRGB"}

        def put(name, **members):
            if self.last.get((name, *members)) != members:  # only what has changed goes over the net to everybody
                self.last[name, *members] = members
                ops.append({"tool": "update_component", "args": {"id": self.ids[name], "members": members}})
        for i in range(ROWS):
            name, value, full, bad = rows[i] if i < len(rows) else ("", "", None, False)
            put(f"m{i}_n", Content=name)
            put(f"m{i}_v", Content=value)
            put(f"m{i}_f_rt", AnchorMax={"x": round(max(.001, min(1, full or 0)), 2) or .001, "y": 1})
            put(f"m{i}_fi", Tint=tint(BAD if bad else HIGH if (full or 0) > .8 and name != "Подкачка" else FINE))
            put(f"m{i}_ti", Enabled=full is not None)
        if ops:
            self.w.call("run_batch", ops=ops)

    def close(self):
        self.shown = False
