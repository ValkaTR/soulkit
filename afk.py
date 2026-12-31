"""Who is there only by their body: gone, or asleep in the headset. The status in Resonite says nothing about it: people fall asleep while «Online», and somebody «Away» may be talking.

Watch.see() is shown everybody once a second and remembers when a head really moved for the last time. A living head in a headset never holds still; one on a table does; a sleeping one lies and breathes. On a screen the head moves only with the mouse and the keys.

  elsewhere  another world is open before them
  off        the headset is off their head: its sensor says so, or it lies there as still as a stone
  asleep     they lie with the headset on, and for a long time nothing but breathing
  still      not moved for a long time: nobody at the screen, most likely

Whoever talks is there, however still the head. For that the mod tells how loud everybody is, one number a second (Watch.hear): nobody's words are listened to and nothing is kept. Snoring comes and goes with the breath, talk does not, so somebody asleep may snore. All of it is a guess: hence the words «похоже».
An older mod shows no turning of the head: then only «elsewhere» is known."""
import math, time

ELSEWHERE, OFF, ASLEEP, STILL = "elsewhere", "off", "asleep", "still"
SCREEN, SCREEN_TURN = .02, 2     # metres and degrees that count as moving at a screen
BREATH, BREATH_TURN = .06, 12    # as much as somebody asleep moves
STONE, STONE_TURN = .003, .5     # less than anybody who wears it
LYING = 40                       # degrees the head leans over
AT_SCREEN, IN_VR = 5 * 60, 10 * 60  # seconds without moving until somebody is «still»
SLEEPS, AGAIN = 8 * 60, 2 * 60   # seconds until somebody who lies is «asleep»; after turning over in their sleep
ROLLED = 5 * 60                  # seconds within which that is turning over and not getting up
ON_TABLE, TAKEN = 3 * 60, 20     # seconds until a headset like a stone, and one whose sensor says so, is «off»
AWAY = 60                        # seconds: enough for somebody whose status is «Away»
LOUD, HEARS = .02, 15            # from this loudness on it is a sound; seconds looked back
TALKS, SNORES = .3, .6           # the part of these seconds with a sound that means talking: at a screen, and in a headset, where people snore
DRIFT = 300                      # seconds: a sleeper slips slowly, that is no movement
JOKE, HEARD = 3 * 3600, 8        # seconds until she jokes about the same sleeper again; metres she sees one from


def shift(a, b):
    return math.dist([a[k] for k in "xyz"], [b[k] for k in "xyz"])


def turned(a, b):
    """Degrees between two rotations."""
    n = math.sqrt(sum(a[k] ** 2 for k in "xyzw") * sum(b[k] ** 2 for k in "xyzw")) or 1
    return math.degrees(2 * math.acos(min(1, abs(sum(a[k] * b[k] for k in "xyzw")) / n)))


def toward(a, b, part):
    """From a a little way to b; for a rotation both signs mean the same."""
    sign = -1 if "w" in a and sum(a[k] * b[k] for k in a) < 0 else 1
    return {k: a[k] + (sign * b[k] - a[k]) * part for k in a}


class Watch:
    def __init__(self):
        self.those = {}   # {id: {"at", "turn": where the head has been, "moved": when it left that, "stone_at", "stone_turn", "stone": the same for the smallest movement, ...}}
        self.joked = {}   # {id: when}
        self.host = None  # the id of the host, once seen

    def see(self, users, now=None):
        """users: as the mod lists them."""
        now, seen = now or time.time(), set()
        for u in users:
            if not (id := u.get("id")):
                continue
            seen.add(id)
            self.host = id if u.get("isLocal") else self.host
            p = self.those.setdefault(id, {"moved": now, "stone": now, "worn": now, "here": now, "slept": 0, "at": None})
            p["vr"], p["tilt"], p["present"], p["on"] = bool(u.get("vr")), u.get("headTilt") or 0, u.get("present", True), u.get("headset", True)
            if p["present"]:
                p["here"] = now
            if p["on"] or not p["vr"]:
                p["worn"] = now
            at, turn = u.get("headPosition"), u.get("headRotation")
            if not at or not turn:
                p["at"], p["moved"], p["stone"] = None, now, now
                continue
            if not p["at"]:
                p.update(at=at, turn=turn, stone_at=at, stone_turn=turn, moved=now, stone=now, seen=now)
                continue
            size = min(max(u.get("scale") or 1, .05), 20)
            far, wide = (BREATH, BREATH_TURN) if p["vr"] else (SCREEN, SCREEN_TURN)
            if self.kind(p, now) == ASLEEP:
                p["slept"] = now
            if shift(at, p["at"]) > far * size or turned(turn, p["turn"]) > wide:
                p.update(at=at, turn=turn, moved=now)
            elif p["vr"]:
                part = min(1, max(0, now - p["seen"]) / DRIFT)
                p.update(at=toward(p["at"], at, part), turn=toward(p["turn"], turn, part))
            if shift(at, p["stone_at"]) > STONE * size or turned(turn, p["stone_turn"]) > STONE_TURN:
                p.update(stone_at=at, stone_turn=turn, stone=now)
            p["seen"] = now
        for id in self.those.keys() - seen:
            del self.those[id]

    def hear(self, levels, now=None):
        """levels: {id: how loud, 0 to 1}, about once a second."""
        now = now or time.time()
        for id, loud in levels.items():
            if not (p := self.those.get(id)):
                continue
            last = p["sounds"] = [x for x in p.get("sounds", ()) if now - x[0] <= HEARS] + [(now, loud >= LOUD)]
            if len(last) >= 6 and sum(on for _, on in last) / len(last) >= (SNORES if p["vr"] else TALKS):
                self.woke(id, now)

    def woke(self, id, now=None):
        """They have said or pressed something: there they are."""
        if p := self.those.get(id):
            p.update(moved=now or time.time(), stone=now or time.time(), slept=0)

    def kind(self, p, now, mood=""):
        if not p["present"]:
            return ELSEWHERE
        if not p["at"]:
            return None
        rest = now - p["moved"]
        if not p["vr"]:
            return STILL if rest > (AWAY if mood == "away" else AT_SCREEN) else None
        if min(rest, now - p["worn"]) > TAKEN or now - p["stone"] > ON_TABLE:
            return OFF
        if p["tilt"] >= LYING and rest > (AGAIN if now - p["slept"] < ROLLED else SLEEPS):
            return ASLEEP
        return STILL if rest > (AWAY if mood == "away" else IN_VR) else None

    def state(self, id, mood="", now=None):
        """None: they are there, as far as anybody can tell; or (kind, for how many minutes). mood: their status in Resonite, which only makes the program less patient."""
        now, p = now or time.time(), self.those.get(id)
        if not p or not (kind := self.kind(p, now, mood)):
            return None
        since = {ELSEWHERE: p["here"], OFF: min(p["stone"], p["worn"]) if now - p["stone"] > ON_TABLE else p["worn"]}.get(kind, p["moved"])
        return kind, int((now - since) // 60)

    def sleeper(self, folk, me, now=None):
        """Somebody asleep near her about whom she has not joked for a long time: one of folk (see crowd.py), or None."""
        now = now or time.time()
        those = [p for p in folk if (p.get("afk") or ("",))[0] == ASLEEP and p["part"] is None and not p.get("cruel") and p.get("mood") not in ("busy", "invisible") and now - self.joked.get(p["id"], 0) > JOKE and shift(p["pos"], me) < HEARD]
        return min(those, key=lambda p: shift(p["pos"], me), default=None)


def said(state):
    """For the console and for her prompt: «похоже, спит прямо в шлеме, 25 мин»."""
    kind, minutes = state
    return {ELSEWHERE: "сейчас в другом мире", OFF: "шлем снят", ASLEEP: "похоже, спит прямо в шлеме", STILL: "давно не двигается, похоже, нет на месте"}[kind] + (f", {minutes} мин" if minutes else "")


def joke(name, minutes, company):
    """What her mind is told."""
    return (f"[Это не сообщение, а то, что происходит] Сейчас тихо. Программа заметила: {name}, похоже, спит прямо в шлеме, уже минут {minutes}. {company}"
            "Тебе хочется тихонько пошутить об этом для тех, кто не спит. Напиши одно короткое предложение: оно появится только на табличке, без голоса, чтобы никого не разбудить. "
            "Шути по-доброму и по-своему, как о друге, без насмешки над телом, храпом или привычками. Не выдумывай, что человек сказал или сделал во сне. Если шутка не идёт, напиши только знак [молчу].")
