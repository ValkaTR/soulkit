"""The task board beside Soul: what somebody wishes from Claude, his plan with its cost and time, the host's yes, no or change, and then how the work goes. hands.py does the work; here it is only shown.

The board is there while there is something to show. A small light flies to the place where Claude is building. Only the host's buttons count: live.py asks who pressed.
Also here: what Soul knows about Claude, and the tool by which she passes a wish on."""
import re, threading, time

import character, relief
from trouble import trouble

YES, NO, EDIT, STOP, UNDO, KEEP, SAVE = 20, 21, 22, 23, 24, 25, 26
BUTTONS = YES, NO, EDIT, STOP, UNDO, KEEP, SAVE
LABELS = {YES: "Купить", NO: "Нет", EDIT: "Изменить", STOP: "Стоп", UNDO: "Вернуть как было", KEEP: "Убрать доску", SAVE: "Сохранить в мир"}
PRICES = .15, .3, .6, 1.2  # dollars: from each of them on, one more dollar sign on the button
STAY = 5 * 60  # seconds it stays after a job
NAME = "ask_claude"
SHOWN = {"asking": (YES, NO, EDIT), "looking": (STOP,), "building": (STOP,), "waiting": ()}


def tool():
    return NAME, ("Передать просьбу Клоду: это другой, большой ИИ, который умеет строить и менять вещи в этом мире (поставить, перекрасить, подвинуть, убрать, починить). Вызывай, когда человек просит, чтобы Клод что-то сделал, или просит построить или изменить что-то в мире, чего ты сама не умеешь. "
                  "Не вызывай для разговоров, музыки, картинок и напоминаний. "
                  "Построенное сначала временное. Если просят его сохранить или оставить («сохрани его», «сохрани всё», «пусть стоит», «закинь в мир»), тоже вызывай, с keep: это бесплатно и сразу."), {
        "type": "object", "properties": {"keep": {"type": "string", "enum": ["last", "all"], "description": "Только когда просят сохранить построенное: last, последнюю вещь («его», «её», «это»); all, все («всё», «их»)"}, "task": {"type": "string", "description": "Только сама просьба, со всеми подробностями, которые назвал человек: что, где, какое. Без имён, и ничего не добавляй от себя"}}, "required": ["task"]}


def note():
    """For the system prompt."""
    return (f"Рядом с тобой работает Клод, большой ИИ компании Anthropic: он строит и меняет вещи в этом мире, а ты передаёшь ему просьбы инструментом ask_claude. Просить может каждый. Клод сначала показывает на доске план, цену и время, и только {character.HOST} решает кнопками «Купить», «Нет», «Изменить»: это настоящие деньги. Построенное пропадёт утром, если {character.HOST} его не сохранит кнопкой «Сохранить в мир» или словами. "
            "Сама ты вещей в мире не строишь. Не говори, что что-то построено или передано, если этого нет в сведениях или в ответе инструмента.\n")


WHY = {"line": "Не передано: у Клода уже полная очередь. Скажи, чтобы попросили позже.", "day": "Не передано: деньги на Клода на сегодня закончились. Скажи об этом.", "guest": "Не передано: у этого человека на сегодня просьбы к Клоду закончились. Скажи об этом по-доброму.",
       "secret": "Не передано: это тайный разговор, а просьбы к Клоду видны всем на доске и уходят в интернет. Скажи об этом."}
KEPT = "Сделано, сохранено в мир навсегда: {}. Скажи об этом одним коротким предложением."
NOT_KEPT = {"unasked": "Не сохранено: сейчас об этом не просили. Просто ответь на то, что тебе сказали.", "host": f"Не сохранено: решает только {character.HOST}, кнопкой «Сохранить в мир» на доске или словами. Скажи об этом.", "none": "Не сохранено: среди временных вещей Клода ничего нет. Если речь о другой вещи, вызови ask_claude ещё раз без keep, и Клод перенесёт её сам.",
            "held": "Не сохранено: кто-то держит эту вещь в руках. Скажи, чтобы отпустили, и пусть попросят ещё раз.", "busy": "Не сохранено: Клод ещё строит. Скажи, что сохранить можно, когда он закончит.", "broken": "Не сохранено: не получилось, подробности в консоли. Так и скажи."}
TAKEN = f"Передано Клоду. Он осмотрится и покажет план на доске рядом с тобой, потом {character.HOST} решит. Ещё ничего НЕ построено. Скажи об этом одним коротким предложением."
TROUBLE = {"key": "ключ Клода не подошёл", "net": "нет связи с Клодом", "money": "деньги на счёте Клода закончились или достигнут лимит", "busy": "Клод сейчас перегружен", "broken": "что-то сломалось, подробности в консоли", "long": "Клод запутался и не закончил", "refusal": "Клод отказался", "purse": "файл claude_spent.json испорчен"}


def money(usd):
    return f"${usd:.2f}" if usd >= .1 or usd <= 0 else f"${usd:.3f}"


KEEPING = re.compile(r"сохран|остав|остаё|остае|закреп|навсегда|навеч|насовсем|постоянн|пусть|пускай|нехай|не (?:убир|удал|снос|трога)|в мир\b|\b(?:sav|keep|kept|stay|permanent|forever|leav|let it|into the world|for good)", re.I)


def buy(usd):
    """What the button says: everybody shall see that it costs money, and roughly how much."""
    return f"{LABELS[YES]} ({'$' * (1 + sum(usd >= p for p in PRICES))})"


def span(seconds):
    s = int(round(seconds))
    return f"{s} с" if s < 60 else f"{s // 60} мин {s % 60:02} с"


def clean(text):
    """For a label: without formatting of somebody else."""
    return " ".join(str(text or "").replace("<", "‹").replace(">", "›").split())


def status(job, line=0):
    """How it stands, for her answers."""
    if not job:
        return ""
    what = f"«{clean(job.task)[:200]}» (просит {job.who})"
    if job.state == "building" and job.plan:
        steps = job.plan["steps"]
        out = f"Клод сейчас строит: {what}. Шаг {max(1, job.step)} из {len(steps)}: {steps[max(1, job.step) - 1] if steps else ''}. Ещё не готово."
    elif job.state == "asking":
        out = f"План Клода висит на доске и ждёт решения {character.HOST}: {what}. Ещё ничего не построено."
    elif job.state in ("waiting", "looking"):
        out = f"Клод осматривается и думает над планом: {what}. Ещё ничего не построено."
    elif job.began and time.time() < job.began + job.worked + 600:
        out = f"Клод закончил работу: {what}. Итог: {result(job)}"
        if job.state == "done" and not job.taken_back:  # else she goes on with what she said before
            out += " Это уже сделано. Раньше в разговоре могло быть «ещё нет», теперь это не так."
            if job.temporary:
                out += " Уже сохранено в мир." if job.saved else " В мир это ещё НЕ сохранено и утром пропадёт. Попросят сохранить, вызови ask_claude с keep; без вызова ничего не сохранится."
    else:
        return ""
    return out + (f" В очереди ещё просьб: {line}." if line else "") + "\n"


def result(job):
    if job.taken_back:
        return "Всё вернули как было."
    match job.state:
        case "done":
            return (clean(job.said) or "Готово.") + (" Сохранено в мир." if job.saved else " Это пока временно, до утра." if job.temporary else "")
        case "stopped":
            return "Остановлено."
        case "refused":
            return f"{character.HOST} сказал нет."
        case "expired":
            return "Никто не решил, план устарел."
    return clean(job.said) if job.why == "said" else f"Не вышло: {TROUBLE.get(job.why, TROUBLE['broken'])}."


def spoken(what, job):
    """What she says by herself about it."""
    if what == "plan":
        return f"У Клода есть план, он на доске. Это примерно {cents(job.planned + job.guess)}. {character.HOST}, решай: купить, нет или изменить?"
    if what == "begin":
        return "Клод начинает строить!"
    if what == "step":
        left = len(job.plan["steps"]) - job.step
        return f"Клод работает: {clean(job.plan['steps'][job.step - 1])}." + (f" Осталось шагов: {left}." if left else " Это последний шаг.")
    if job.state == "done":
        return f"Клод закончил! {clean(job.said)}"
    if job.state == "refused":
        return "Хорошо, не строим."
    if job.state == "stopped":
        return "Клод остановился." + (" Можно вернуть всё как было." if job.began else "")
    if job.state == "expired":
        return "План Клода никто не подтвердил, я его убрала."
    return f"У Клода не получилось. {result(job)}"


def cents(usd):
    n = max(1, round(usd * 100))
    if n >= 100:
        return f"{usd:.1f} доллара"
    one, few = n % 10 == 1 and n != 11, n % 10 in (2, 3, 4) and n not in (12, 13, 14)
    return f"{n} " + ("цент" if n == 1 else "цент " if one else "цента" if few else "центов").strip()  # with the space: 21, which is plural in English


def words(job, purse, changing=False, line=0):
    """The three texts of the board: (who and what, the plan, the figures)."""
    top = {"waiting": "Просьба ждёт", "looking": "Клод смотрит и думает", "asking": "План Клода", "building": "Клод строит", "done": "Готово", "failed": "Не вышло", "stopped": "Остановлено", "refused": "Отказано", "expired": "План устарел"}[job.state]
    head = f"<b>{top}</b>\n<size=70%>Просит {clean(job.who)}: {clean(job.task)[:180]}</size>"
    body = []
    if job.over and (job.began or job.state != "refused"):
        body.append(result(job))
    elif job.plan:
        body.append(clean(job.plan["understood"]))
    if job.plan and job.plan["steps"] and job.state in ("asking", "building", "done", "stopped", "looking"):
        for n, s in enumerate(job.plan["steps"], 1):
            done = job.state == "done" or job.began and n < job.step
            now = job.state == "building" and n == max(1, job.step)
            body.append(f"<color=#7fd08a>+ {clean(s)}</color>" if done else f"<color=#ffb45a><b>&gt; {clean(s)}</b></color>".replace("&gt;", "›") if now else f"<color=#b8c0e0>{n}. {clean(s)}</color>")
    if not body:
        body.append("Осматриваю мир...")
    if changing:
        body.append("<color=#ffb45a><b>Скажи или напиши, что изменить.</b></color>")
    foot = []
    if job.guess and job.state in ("asking", "building", "done", "stopped", "failed"):
        foot.append(f"Оценка: {money(job.planned + job.guess)}, {span(job.guess_time)}")
    foot.append(f"Эта работа: {money(job.usd)}" + (f", {span(job.seconds())}" if job.began else ""))
    foot.append(f"Всего потрачено: {money(purse.get('spent_usd', 0))}   Осталось: {money(purse.get('balance_usd', 0))}" if purse else "Файл claude_spent.json не читается")
    if job.state == "asking":
        foot.append("<color=#ffb45a>Это настоящие деньги, не игра.</color>")
    if line:
        foot.append(f"В очереди: {line}")
    return head, "\n".join(body), "\n".join(foot)


class Board:
    """The board in the world."""

    def __init__(self, w, hands, side, own):
        """side: the slot it hangs on; own: whether that is her real body, or only something that turns to the viewer."""
        self.w, self.hands, self.changing, self.hidden, self.shown, self.gone = w, hands, False, True, {}, None
        self.ids = self.build(side, own)
        self.light = None
        self.closed = threading.Event()
        threading.Thread(target=self.run, daemon=True).start()

    def build(self, side, own):
        vec = lambda *a: dict(zip("xyzw", a))
        col = lambda h, a=1.0, g=1.0: {"baseColor": {**{c: int(h[i:i + 2], 16) / 255 * g for c, i in (("r", 0), ("g", 2), ("b", 4))}, "a": a}, "profile": "sRGB"}
        x = "FrooxEngine.UIX."
        slots = [{"id": "top", "name": "Claude Board", "position": vec(*((-1.38, 1.27, -.42) if own else (.8, 0, -.1))), "rotation": vec(0, *((-.4226, 0, .9063) if own else (0, 0, 1))), "scale": vec(*(.0007,) * 3), "active": False,
                  "components": [{"id": "c", "type": x + "Canvas", "members": {"Size": vec(820, 940), "StartingOffset": -480}}]}]

        def rect(i, parent, x0, y0, x1, y1, tint=None, button=False, name="Part"):
            slots.append({"id": i, "name": name, "parent": "@" + parent, "components": [{"id": i + "_r", "type": x + "RectTransform", "members": {"AnchorMin": vec(x0, y0), "AnchorMax": vec(x1, y1)}},
                          *([{"id": i + "_i", "type": x + "Image", "members": {"Tint": col(tint, .95)}}] if tint else []), *([{"id": i + "_b", "type": x + "Button"}] if button else [])]})

        def text(i, parent, size, color, align="Left", up="Top", content=""):
            rect(i + "_s", parent, .03, .04, .97, .96, name="Text")
            slots[-1]["components"].append({"id": i, "type": x + "Text", "members": {"Content": content, "Color": col(color), "Size": float(size), "HorizontalAlign": align, "VerticalAlign": up, "HorizontalAutoSize": True, "VerticalAutoSize": True, "AutoSizeMin": 10.0, "AutoSizeMax": float(size)}})
        rect("bg", "top", 0, 0, 1, 1, "10163a", name="Background")
        for i, y0, y1, size, color, up in (("head", .81, .985, 46, "ffd9a0", "Middle"), ("body", .33, .8, 36, "fff2e0", "Top"), ("foot", .155, .32, 30, "99ccff", "Middle")):
            rect(i, "bg", .03, y0, .97, y1, "1a2150" if i == "body" else None, name=i.capitalize())
            text(i + "_t", i, size, color, up=up)
        for k, x0, x1, tint in ((YES, .03, .325, "2f8f4e"), (NO, .3375, .6325, "a4582c"), (EDIT, .645, .97, "3a4690"), (STOP, .03, .97, "a4582c"), (UNDO, .03, .325, "6a4fa0"), (SAVE, .3375, .6325, "2f8f4e"), (KEEP, .645, .97, "3a4690")):
            rect(f"k{k}", "bg", x0, .025, x1, .145, tint, True, LABELS[k])
            slots[-1]["active"] = False
            text(f"k{k}_t", f"k{k}", 42, "ffffff", "Center", "Middle", LABELS[k])
        relief.Kit(self.w).dress(slots, {"bg_i": relief.PANEL, "body_i": relief.SUNK})
        r = self.w.call("bulk_build", undoable=False, parentId=side, spec={"slots": slots})
        if r.get("memberErrors"):
            raise RuntimeError(f"board: {r['memberErrors']}")
        return r["ids"]

    def pressable(self):
        """[(number, id of the button)], for wire() in live.py."""
        return [(k, self.ids[f"k{k}_b"]) for k in BUTTONS]

    def again(self):
        """In her other language."""
        self.shown = {}
        self.w.call("run_batch", ops=[{"tool": "update_component", "args": {"id": self.ids[f"k{k}_t"], "members": {"Content": LABELS[k]}}} for k in BUTTONS])

    def run(self):
        while not self.closed.wait(.5):
            try:
                self.draw()
                self.fly()
            except Exception as e:  # the world may be gone; the main thread sees that by itself
                if getattr(self.w, "lost", False):
                    return
                trouble("доска:", e)
                self.closed.wait(5)

    def draw(self):
        job = self.hands.job
        if job and job is not self.gone and job.over and time.time() > (job.ended or 0) + STAY:
            self.gone = job
        here = bool(job) and job is not self.gone
        if not job or job.state != "asking":
            self.changing = False
        ops, now = [], {"top": here}
        if here:
            keys = SHOWN.get(job.state, (*((UNDO,) if job.began and not job.taken_back else ()), *((SAVE,) if job.temporary and not job.saved and not job.taken_back else ()), KEEP))
            now.update({f"k{k}": k in keys for k in BUTTONS})
            if job.state == "asking":
                now[f"k{YES}_t"] = buy(job.planned + job.guess)
            now.update(zip(("head_t", "body_t", "foot_t"), words(job, self.hands.money(), self.changing, len(self.hands.line))))
        for k, v in now.items():
            if self.shown.get(k) != v:
                ops.append({"tool": "update_slot", "args": {"id": self.ids[k], "active": v}} if isinstance(v, bool) else {"tool": "update_component", "args": {"id": self.ids[k], "members": {"Content": v}}})
        if ops:
            self.w.call("run_batch", ops=ops)
            self.shown.update(now)

    def fly(self):
        """The light where he works."""
        job, at = self.hands.job, self.hands.kit.at
        if not job or job.state != "building" or not at:
            if self.light:
                self.w.call("destroy", id=self.light["l"], undoable=False)
                self.light = None
            return
        b = self.w.call("bounds", id=at).get("bounds") or {}
        if "center" in b and max(b["size"].values()) < 20:
            p = {"x": b["center"]["x"], "y": b["max"]["y"] + .25, "z": b["center"]["z"]}
        else:
            p = self.w.call("get_slot_transform", id=at)["global"]["position"]
            p["y"] += .25
        if not self.light:
            amber = lambda g: {"baseColor": {"r": 1 * g, "g": .6 * g, "b": .2 * g, "a": 1}, "profile": "sRGB"}
            r = self.w.call("bulk_build", undoable=False, parentId="Root", spec={"slots": [{"id": "l", "name": light(), "persistent": False, "position": p, "components": [
                {"id": "m", "type": "SphereMesh", "members": {"Radius": .05}}, {"id": "p", "type": "PBS_Metallic", "members": {"AlbedoColor": amber(1), "EmissiveColor": amber(3)}}, {"id": "r", "type": "MeshRenderer", "members": {"Mesh": "@m"}},
                {"id": "g", "type": "Light", "members": {"LightType": "Point", "Color": amber(1), "Intensity": 1.0, "Range": 3.0}}]}]})
            self.light = r["ids"]
            self.w.call("edit_list", id=self.light["r"], member="Materials", values=[{"$ref": self.light["p"]}], undoable=False)
        self.w.call("update_slot", id=self.light["l"], position=p)

    def close(self):
        self.closed.set()
        if self.light:
            self.w.call("destroy", id=self.light["l"], undoable=False)
            self.light = None


def light():
    return f"{character.me.stem} Claude Light"
