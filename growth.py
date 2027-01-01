"""How big she is: she grows and shrinks when somebody asks, softly, and never so far that Resonite begins to wobble. The same for a body the program has built and for that of a user.

Only the body changes. What people read and press keeps its size, and moves aside for a large body. While somebody carries her she stays as she is."""
import math, re, threading, time

import teleport
from trouble import trouble

NAME = "change_size"
LEAST, MOST = 20, 300  # percent of her usual size
TALL = 150  # centimetres, with the ears, when she is as usual
SLOW, STEP = 1.1, .03  # seconds for twice or half the size, and between two steps
ROOM = .35  # metres that the panel gives way for each time her size is added
ASIDE = "pan", "bub", "tag", "plate_at", "mini"  # what stands beside her

# what a small mind overlooks: it says that it has grown, and has not. So the program tells it what is wanted, see wish()
ASKED = re.compile(r"\b(?:стань|станешь|стать|сделайся|будь|вернись|вырасти|вырастешь|подрасти|расти|уменьшись|уменьшиться|увеличься|увеличиться|меняй рост|верни)\b|\bраз\w* (?:больш|меньш)|\b(?:grow|shrink|become|get|turn|be|make yourself|go back|back to|return)\b|\btimes (?:bigger|smaller|larger)", re.I)
NOT = re.compile(r"\bне (?:\w+ )?(?:раст|выраст|уменьш|увелич|стан|меня)|\b(?:don'?t|do not|never)\b|(?:больше|меньше) (?:похож|не\b|\w+т?ься\b)|\b(?:сколько|почему|зачем|why|how (?:big|tall))\b", re.I)
USUAL = re.compile(r"(?:обычн|нормальн|прежн)\w*|\bк? ?сво(?:ему|й) рост|\b(?:normal|usual|regular|original)\b", re.I)
SMALL, LARGE = re.compile(r"меньш|уменьш|маленьк|\bнизк|shrink|small", re.I), re.compile(r"больш|увелич|выраст|подраст|\bрасти\b|высок|grow|\bbig|large|tall", re.I)
TINY, HUGE = re.compile(r"крош|малюсеньк|самым? маленьк|муравь|tiny|smallest|\bant\b", re.I), re.compile(r"огромн|гигант|великан|самым? (?:больш|высок)|как (?:дом|гора|слон)|huge|giant|biggest|enormous|as a house", re.I)
BIT = re.compile(r"чуть|немно|слегка|a (?:bit|little)|slightly", re.I)
TIMES = ((re.compile(r"вдвое|в два раза|twice|double|\bhalf", re.I), 2), (re.compile(r"втрое|в три раза|three times|triple", re.I), 3), (re.compile(r"тысяч|thousand", re.I), 1000), (re.compile(r"в сто раз|hundred", re.I), 100), (re.compile(r"в десять раз|ten times", re.I), 10))
WISH = "\n\n[Это не слова человека, а сведения от программы: похоже, человек просит изменить твой рост. Сейчас он {now}% от обычного. Если согласен, сначала вызови change_size, percent {to}, и только потом ответь. Без вызова ничего не изменится, тогда честно скажи, что остаёшься прежнего роста.]"
LIMIT = f"\n[Столько нельзя: можно только от {LEAST}% до {MOST}%, дальше мир начинает дрожать. Скажи об этом честно.]"
DOING = "\n\n[Это не слова человека, а сведения от программы: твой рост уже меняется, как просили, станет {to}% от обычного. Вызывать ничего не нужно, просто ответь.]"
FACT = "\n\n[Это не слова человека, а сведения от программы: сейчас твой рост {now}% от обычного, это примерно {tall}.]"
REFUSES = re.compile(r"не (?:хочу|буду|стану|могу|хочется|надо|стоит)|оста(?:юсь|нусь)|прежн|\bнет\b|лучше так|\bno\b|\bnot\b|n't\b|\bstay|\brather\b|держ", re.I)  # else whoever agrees in words does it, too
HOW = re.compile(r"(?:как(?:ой|ого|ая)|сколько|насколько)\b.{0,25}(?:рост|размер|высок|больш|маленьк)|\bhow (?:big|tall|small|large)\b|\b(?:what|your) (?:size|height)", re.I)


def wish(text, now):
    """What size these words ask for, in percent, or None. Not cut to the limits: that is told to whoever asks."""
    if NOT.search(text) or not ASKED.search(text):
        return None
    if m := re.search(r"(\d+)\s*(?:%|процент|percent)", text, re.I):
        return int(m[1])
    small, large = SMALL.search(text), LARGE.search(text)
    if USUAL.search(text) and not (small or large):
        return 100
    many = next((n for rule, n in TIMES if rule.search(text)), None) or (m := re.search(r"в (\d+) раз|(\d+) times", text, re.I)) and int(m[1] or m[2])
    if many and (small or large or "half" in text.lower()):
        return max(1, round(now * many if large and not small else now / many))
    if TINY.search(text):
        return LEAST
    if HUGE.search(text):
        return MOST
    if bool(small) == bool(large):
        return None
    k = (1.3 if large else .75) if BIT.search(text) else 2 if large else .5
    return max(LEAST, min(MOST, round(now * k)))


def tool(now=100):
    return NAME, (f"Плавно вырасти или уменьшиться: меняет твой рост в мире. Бери, когда просят стать больше, меньше или обычного роста, или если тебе самой так захотелось. Сейчас твой рост {now}% от обычного. "
                  f"percent: каким он станет в процентах от обычного, от {LEAST} до {MOST}; 100 значит обычный. «Вдвое меньше» значит вдвое меньше, чем сейчас."), {
        "type": "object", "properties": {"percent": {"type": "integer", "description": f"Новый рост, {LEAST}–{MOST}; 100 обычный"}}, "required": ["percent"]}


def tall(percent):
    return f"{TALL * percent / 100:.0f} см" if percent < 67 else f"{TALL * percent / 10000:.1f} м".replace(".", ",")


def note(now):
    """For her prompt, as long as she is not as usual."""
    return f"Сейчас ты не обычного роста: {now}%, это примерно {tall(now)}. Люди это видят.\n" if now != 100 else ""


class Growth:
    def __init__(self, w, ids, body, done=lambda: None):
        """done: called when she has reached a new size."""
        self.w, self.ids, self.body, self.done = w, ids, body, done
        self.real, self.lock, self.turn, self.asked = bool(getattr(body, "user", False)), threading.Lock(), 0, 0  # asked: how often her mind has called
        look = lambda i: w.call("get_slot_transform", id=i)["local"]
        self.usual = 1 if self.real else look(body.id)["scale"]["x"]
        self.now = self.to = 100  # to: what she is on the way to
        self.beside = {k: look(ids[k])["position"] for k in ASIDE if k in ids}
        self.fronts = {} if self.real else {k: look(ids[k])["scale"]["x"] for k in ("side", "little") if k in ids}  # they hang on the body and must not grow with it
        self.gliding, self.away = False, set()  # away: panels that somebody has put elsewhere, see panels.py
        self.now = 100 if self.mend() else self.see()

    def mend(self):
        """A user who was let go in the wrong moment, or whose program ended while somebody carried him, keeps the size he had in the hand. Sizes of his own are whole percents, so any other is such a mistake: back to what he was. Returns whether it was one."""
        if not self.real or self.gliding or self.held():
            return False
        percent = 100 * self.w.call("get_slot_transform", id=self.body.id)["local"]["scale"]["x"] / self.usual
        if abs(percent - round(percent)) < .02:
            return False
        print(f"рост: {percent:.2f}% это сбой после рук, снова {self.now}%", flush=True)
        self.put(self.now)
        return True

    def see(self):
        """How big she is now, in percent. A user keeps the size when the program starts anew."""
        self.now = round(100 * self.w.call("get_slot_transform", id=self.body.id)["local"]["scale"]["x"] / self.usual) if not self.held() else self.now
        return self.now

    def held(self):
        """Whether somebody carries her, or a chair holds her."""
        return teleport.held(self.w.call, self.body.id if self.real else self.ids["root"])

    def use(self, given):
        """What her mind reads as the result. The growing goes on while she already answers."""
        self.asked += 1
        to = given.get("percent")
        if isinstance(to, bool) or not isinstance(to, (int, float)) or not math.isfinite(to) or to <= 0:
            return "Ошибка: нужно число percent, 100 значит обычный рост. Ничего не изменилось."
        if self.held():
            return "Ошибка: тебя сейчас держат на руках или ты сидишь, поэтому рост не меняется. Скажи, что сначала тебя надо поставить."
        was, want = self.see(), round(to)
        to = max(LEAST, min(MOST, want))
        if to == was:
            return f"Ничего не изменилось: твой рост и так {was}%, примерно {tall(was)}." + ("" if to == want else f" Дальше нельзя: можно от {LEAST}% до {MOST}%, иначе мир начинает дрожать.")
        with self.lock:
            self.turn, self.to = self.turn + 1, to
        threading.Thread(target=self.glide, args=(was, to, self.turn), daemon=True).start()
        return (f"Готово: ты прямо сейчас плавно {'растёшь' if to > was else 'уменьшаешься'}, это секунда-другая. Было {was}%, станет {to}% от обычного роста, примерно {tall(to)}." +
                ("" if to == want else f" Просили {want}%, но можно только от {LEAST}% до {MOST}%: дальше мир начинает дрожать.") + " Скажи об этом коротко и по-своему, как тебе оттуда видно мир; процентов называть не нужно.")

    def glide(self, was, to, turn):
        """In equal steps for the eye: from 50 to 100 as fast as from 100 to 200. A newer wish takes over where this one is."""
        far = math.log(to / was)
        self.gliding = True
        self.away = {i for i in ("pan", "bub") if "home_" + i in self.ids and self.w.members(self.ids["home_" + i])["Value"]["value"] != self.w.call("get_slot_transform", id=self.ids[i])["local"]["position"]}
        begin, takes = time.time(), max(.6, SLOW * abs(far) / math.log(2))
        try:
            while turn == self.turn:
                part = min(1, (time.time() - begin) / takes)
                if self.held():  # picked up on the way: she stays as she is until somebody asks again
                    break
                self.put(to if part == 1 else was * math.exp(far * (1 - math.cos(math.pi * part)) / 2))
                if part == 1:
                    break
                time.sleep(STEP)
            if turn == self.turn:
                self.done()
        except Exception as e:
            if not self.w.lost:
                trouble("рост:", e)
        finally:
            if turn == self.turn:
                self.gliding = False

    def put(self, percent):
        k = percent / 100
        even = lambda x: dict.fromkeys("xyz", x)
        homes = []
        ops = [(self.body.id, {"scale": even(self.usual * k)}), *((self.ids[i], {"scale": even(s / k)}) for i, s in self.fronts.items())]
        for i, p in self.beside.items():
            if i == "tag" and not self.real:  # above her head
                ops.append((self.ids[i], {"position": {**p, "y": p["y"] * k}}))
            else:
                at = {**p, "x": p["x"] + math.copysign(ROOM * max(0, k - 1), p["x"])}
                if "home_" + i in self.ids:
                    homes.append((self.ids["home_" + i], at))
                if i not in self.away:
                    ops.append((self.ids[i], {"position": at}))
        self.w.call("run_batch", ops=[*({"tool": "update_slot", "args": {"id": i, **a}} for i, a in ops), *({"tool": "update_component", "args": {"id": i, "members": {"Value": at}}} for i, at in homes)])
        self.now = round(percent)
