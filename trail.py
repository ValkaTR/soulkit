"""What has happened to her, for «ты где был?»: «стой здесь и никуда не уходи», and then somebody takes her in the hand and carries her away.

Once a second the program looks whose hand holds her (Life.trace). It writes down who asked her to stay and where, who carried her off, from where to where and when, whom she teleported for, and where she went by herself.
Set down elsewhere by anybody but the host or whoever has asked her to stay, she goes back to her post by herself (post, Life.to_post).
Kept for half a day in logs/trail.json, so she still knows it after a restart. Only what can be seen by everybody in the world is in it, no words of anybody."""
import json, math, os, pathlib, re, time

import character

KEEPS, MOST, SHOWN = 12 * 3600, 40, 6  # seconds; events in the file; and in her prompt
LET_GO = 3           # seconds without a hand before she counts as set down: people change hands
AGAIN = 60           # seconds within which the same person taking her again is still the same way
MOVED = 5            # metres: less is petting or making room
WAITS, TIMES, GUEST = 30, 3, 10 * 60  # seconds before she goes back to her post; how often, for whoever carries her off again and again wants to play and not to fight; seconds the word of a guest holds
STAY, TAKEN, SENT, WENT, BACK = "stay", "taken", "sent", "went", "back"
ASKS = re.compile(r"\bгде (?:же )?(?:ты|тебя) (?:\w+ )?(?:был[аи]?|пропада\w+|ходил[аи]?|гулял[аи]?|носило)\b|\bты где (?:\w+ )?(?:был[аи]?|пропада\w+|ходил[аи]?|гулял[аи]?)\b|\bкуда (?:же )?ты (?:\w+ )?(?:дел(?:ся|ась)|пропал[аи]?|исчез(?:ла)?|уш(?:[её]л|ла)|уходил[аи]?|подевал\w+|девал\w+)\b|\bкак (?:же )?ты (?:здесь|тут|сюда) (?:\w+ )?(?:оказал\w+|очутил\w+|попал[аи]?)\b"
                  r"|\bкто (?:же )?тебя (?:\w+ )?(?:ун[её]с(?:ла)?|утащил\w*|забрал\w*|взял\w*|схватил\w*|таскал\w*|носил\w*|украл\w*|похитил\w*|перен[её]с(?:ла)?|притащил\w*|прин[её]с(?:ла)?)\b|\bпочему ты (?:\w+ )?(?:уш(?:[её]л|ла)|не (?:там|на месте|осталась|остался|стоишь))\b|\bя (?:же |ведь )?(?:тебя |тебе )?(?:просил\w*|велел\w*|говорил\w*|сказал\w*)\b.{0,30}\b(?:сто(?:ять|й)|никуда|не уходи\w*|остав\w+|остан\w+)\b"
                  r"|\bwhere (?:were|have) you\b|\bwhere did you (?:go|disappear|run)\b|\bhow did you (?:get|end up|come) here\b|\bwho (?:took|carried|grabbed|stole|moved|brought|kidnapped) you\b|\bwhy (?:did you leave|aren'?t you (?:there|where)|didn'?t you stay)\b|\bi (?:told|asked) you to (?:stay|wait|stand)\b", re.I)


def far(a, b):
    return math.dist([a[k] for k in "xyz"], [b[k] for k in "xyz"])


class Trail:
    def __init__(self, home):
        self.file, self.hold, self.since = pathlib.Path(home) / "logs" / "trail.json", None, time.time()  # hold: whose hand she is in just now
        self.load()

    def load(self):
        """Read anew each time: somebody may have been forgotten meanwhile."""
        try:
            self.all = [x for x in json.loads(self.file.read_text()) if x["kind"] in (STAY, TAKEN, SENT, WENT, BACK) and x["at"]]
        except (OSError, ValueError, KeyError, TypeError):
            self.all = []

    def add(self, kind, world, who=None, pos=None, spot="", now=None, **more):
        """who: {"key", "name"}, or None for her own will; spot: how the place is called, «у ёлки», or ""."""
        now = now or time.time()
        self.load()
        self.all = [x for x in self.all if x["at"] > now - KEEPS][1 - MOST:] + [{"kind": kind, "at": now, "world": world, "who": who, "pos": pos, "spot": spot, **more}]
        self.save()

    def forget(self, key):
        """Whoever wants to be forgotten is in no trail either."""
        self.load()
        self.all, before = [x for x in self.all if (x["who"] or {}).get("key") != key], len(self.all)
        if len(self.all) < before:
            self.save()

    def save(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        new = self.file.with_suffix(".tmp")
        with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(json.dumps(self.all, ensure_ascii=False, indent=1) + "\n")
        os.replace(new, self.file)

    def see(self, who, pos, spot, world, now=None):
        """Once a second. who: whose hand holds her, or None; spot: a function that names the place she is at. Returns the event when somebody has just carried her off and set her down."""
        now, h = now or time.time(), self.hold
        if h and h["world"] != world:
            h = self.hold = None
        if who and h and h["who"]["key"] == who["key"]:
            h.update(last=now, pos=pos)
            return None
        done = None
        if h and (who or now - h["last"] > LET_GO):
            self.hold = None
            done = self.set_down(h, pos, spot(), now)
        if who:
            self.hold = {"who": who, "from": pos, "spot": spot(), "at": now, "last": now, "pos": pos, "world": world}
        return done

    def set_down(self, h, pos, spot, now):
        self.load()
        old = self.all[-1] if self.all else None
        if old and old["kind"] == TAKEN and old["who"]["key"] == h["who"]["key"] and old["world"] == h["world"] and h["at"] - old["until"] < AGAIN:
            old.update(until=h["last"], pos=pos, spot=spot, metres=round(far(old["from"], pos)))
            self.save()
            return old
        if far(h["from"], pos) < MOVED:
            return None
        self.add(TAKEN, h["world"], h["who"], pos, spot, h["at"], until=h["last"], metres=round(far(h["from"], pos)), was=h["spot"], **{"from": h["from"]})
        return self.all[-1]

    def post(self, world, pos, now=None):
        """Where she has been asked to stay and is no longer, because somebody has carried her off: that event, or None."""
        now = now or time.time()
        self.load()
        i = next((i for i in reversed(range(len(self.all))) if self.all[i]["kind"] == STAY), None)
        if i is None or self.hold:
            return None
        order, since = self.all[i], self.all[i + 1:]
        host = order["who"]["key"] == "host"
        if order.get("over") or order["world"] != world or not order["pos"] or now - order["at"] > (KEEPS if host else GUEST) or far(order["pos"], pos) < MOVED:
            return None
        if not since or since[-1]["kind"] != TAKEN or now - since[-1]["until"] < WAITS or any(x["kind"] in (SENT, WENT) or x["kind"] == TAKEN and x["who"]["key"] in ("host", order["who"]["key"]) for x in since):
            return None
        return order if sum(x["kind"] == BACK for x in since) < TIMES else None

    def free(self):
        """She need not stay any longer."""
        self.load()
        if any(x["kind"] == STAY and not x.get("over") for x in self.all):
            self.all = [{**x, "over": True} if x["kind"] == STAY else x for x in self.all]
            self.save()

    def card(self, text, world, name, now=None):
        """For her answer, when somebody asks where she has been. name: a function, what to call {"key", "name"} in front of whoever asks."""
        if not ASKS.search(text or ""):
            return ""
        now = now or time.time()
        self.load()
        those = [x for x in self.all if x["at"] > now - KEEPS]
        last = next((i for i in reversed(range(len(those))) if those[i]["kind"] == STAY), 0)
        those = those[last:][-SHOWN:] if len(those) - last <= SHOWN else [those[last], *those[1 - SHOWN:]]
        was_, left, gone, back = ("был", "ушёл", "уходил", "вернулся") if character.me.he else ("была", "ушла", "уходила", "вернулась")
        clock = lambda t: time.strftime("%H:%M", time.localtime(t))
        def line(x):
            who = name(x["who"]) if x["who"] else ""
            at = f" {x['spot']}" if x["spot"] else ""
            there = f" Это было в другом мире, «{x['world']}»." if x["world"] != world else ""
            if x["kind"] == STAY:
                return f"- {clock(x['at'])}: {who} просит тебя стоять{at or ' на месте'} и никуда не уходить." + there
            if x["kind"] == TAKEN:
                was = f", ты {was_} {x['was']}" if x.get("was") else ""
                return f"- {clock(x['at'])}: тебя взяли на руки и унесли{was}. Вот кто это сделал: {who}. В {clock(x['until'])} тебя поставили{at or ' в другом месте'}, это {x['metres']} м от того места, где взяли." + there
            if x["kind"] == SENT:
                return f"- {clock(x['at'])}: по просьбе, просил вот кто: {who}, ты телепортировалась. Дальше ты {was_}{at or ' в другом месте'}." + there
            if x["kind"] == BACK:
                return f"- {clock(x['at'])}: ты сама {back} на место, где тебя просили стоять{at}." + there
            return f"- {clock(x['at'])}: ты сама {left} погулять. Дальше ты {was_}{at or ' в другом месте'}." + there
        rows = [line(x) for x in those]
        if h := self.hold:
            rows.append(f"- {clock(h['at'])}: тебя взяли на руки и держат до сих пор: {name(h['who'])}.")
        if not rows:
            return f"Собеседник спрашивает, где ты {was_}. Программа следит за этим с {clock(self.since)}: за это время никто тебя не уносил, и сама ты никуда не {gone}. Так и скажи, коротко.\n"
        own = any(x["kind"] in (SENT, WENT) for x in those)
        stolen = any(x["kind"] == TAKEN for x in those) or bool(h)
        return (f"Собеседник спрашивает, где ты {was_} и что случилось. Это записала программа, это точно:\n" + "\n".join(rows) + "\nРасскажи это коротко, живо и по порядку, своими словами: кто, откуда и куда. Имена и места не меняй, ничего не выдумывай."
                + (f" Сама ты с места не {gone}, это тебя унесли: так и скажи." if stolen and not own else "") + "\n")
