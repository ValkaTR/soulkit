"""People in a world stand in groups, small, middle and large, and some stand alone. Which groups there are, whom to visit, and where there is a free place among them.

somebody here is a dict: {"id", "name", "pos": the head {"x", "y", "z"}, "yaw": which way they look in degrees or None, "part": None or another part of the world, "host", "here": they are there and awake, "afk": None or what afk.py has seen, "crown": for somebody lying, which way the top of the head points, "mood": the status in Resonite if it is known, else ""}
A group: people an arm's length or two from each other, and not back to back. Whoever is «Busy» or «Away» is not bothered. Whoever is really gone or asleep, whatever the status says, is not greeted: they are only sniffed at, once in a while :3
Only numbers and rays here: who decides whether to go is roam.py and the mind, how to get there is steps.py."""
import math, random

import afk, character
from steps import ASKS

LINK, TOUCH = 2.4, 1.5   # metres between two who stand together; so near they do in any case
BACKS = 115              # degrees: both look away from each other by more than that: two groups, back to back
FLOOR = 1.8              # metres up or down: another floor
SMALL, MIDDLE = 3, 6     # so many people at most
PRIVATE = 1.7            # metres: two so near, face to face, and nobody else: perhaps they want to be alone
ROOM = .95               # metres kept to everybody
BEFORE = 1.7             # metres in front of one who stands alone
SNIFF = .85              # metres to somebody who is away
AGAIN, SNIFFS = 25 * 60, 45 * 60  # seconds until she visits the same people again; and sniffs at the same person
LET = "busy", "invisible"  # whoever has set this wants to be left in peace


def flat(a, b):
    return math.hypot(a["x"] - b["x"], a["z"] - b["z"])


def bearing(a, b):
    return math.degrees(math.atan2(b["x"] - a["x"], b["z"] - a["z"]))


def apart(a, b):
    return abs((a - b + 180) % 360 - 180)


def looks(a, b):
    """By how many degrees a looks past b; None if nobody knows."""
    return None if a.get("yaw") is None else apart(a["yaw"], bearing(a["pos"], b["pos"]))


def together(a, b):
    far = flat(a["pos"], b["pos"])
    if a["part"] != b["part"] or far > LINK or abs(a["pos"]["y"] - b["pos"]["y"]) > FLOOR:
        return False
    x, y = looks(a, b), looks(b, a)
    return far <= TOUCH * .6 or x is None or y is None or min(x, y) < BACKS


def blobs(folk):
    """All who are there, by groups, the largest first: [[one of folk]]. A group of one is somebody alone."""
    left, out = [f for f in folk if f.get("pos")], []
    while left:
        now = [left.pop(0)]
        for a in now:  # grows while it is gone through
            for b in [b for b in left if together(a, b)]:
                now.append(b)
                left.remove(b)
        out.append(now)
    return sorted(out, key=lambda g: (-len(g), not any(p.get("host") for p in g)))


def middle(blob):
    return {k: sum(p["pos"][k] for p in blob) / len(blob) for k in "xyz"}


def open_to(p):
    """Whether this person may be approached and waved at."""
    return bool(p.get("here", True)) and p.get("mood") not in (*LET, "away") and not p.get("cruel")


def private(blob):
    if len(blob) != 2 or flat(blob[0]["pos"], blob[1]["pos"]) > PRIVATE:
        return False
    x, y = looks(*blob), looks(*blob[::-1])
    return x is not None and y is not None and max(x, y) < 40


def key(blob):
    return frozenset(p["id"] for p in blob)


def among(me, blob):
    """Whether she stands with them already."""
    return any(p["part"] is None and flat(me, p["pos"]) <= LINK and abs(me["y"] - p["pos"]["y"]) < FLOOR + 1 for p in blob)


def side_by_side(blob):
    """Which way they all look, in degrees, if they stand before something, a mirror or a screen, and not around a middle; else None."""
    known = [math.radians(p["yaw"]) for p in blob if p.get("yaw") is not None]
    if len(known) < 2 or len(known) < len(blob):
        return None
    x, z = sum(map(math.sin, known)) / len(known), sum(map(math.cos, known)) / len(known)
    return math.degrees(math.atan2(x, z)) if math.hypot(x, z) > .85 else None


def spots(blob, me):
    """Places where she could join them, the best first: [{"x", "z", "y": as high as their heads, "yaw"}]. In a ring the widest gap, facing the middle; before a mirror the end of the row; with somebody alone before their eyes, a little aside."""
    c, out = middle(blob), []
    def add(x, z, yaw, cost):
        at = {"x": x, "y": c["y"], "z": z}
        near = min(flat(at, p["pos"]) for p in blob)
        if near >= ROOM * .98:
            out.append((cost - 1.6 * min(near, 1.5) + .06 * flat(me, at), {**at, "yaw": yaw}))
    if len(blob) == 1:
        p = blob[0]
        look = p["yaw"] if p.get("yaw") is not None else bearing(p["pos"], me)
        for off in (0, 25, -25, 50, -50, 80, -80, 120, -120):
            a = math.radians(look + off)
            x, z = c["x"] + BEFORE * math.sin(a), c["z"] + BEFORE * math.cos(a)
            add(x, z, look + off + 180, abs(abs(off) - 25) / 45)
    elif (look := side_by_side(blob)) is not None:
        a = math.radians(look + 90)
        along = [(p["pos"]["x"] - c["x"]) * math.sin(a) + (p["pos"]["z"] - c["z"]) * math.cos(a) for p in blob]
        for far in (max(along) + 1.1, min(along) - 1.1, max(along) + 1.7, min(along) - 1.7):
            add(c["x"] + far * math.sin(a), c["z"] + far * math.cos(a), look, abs(far) / 4)
    if len(blob) > 1:
        ring = min(max(sum(flat(c, p["pos"]) for p in blob) / len(blob), .9), 3.2)
        for more in (0, .4, .9):
            for a in range(0, 360, 15):
                r = math.radians(a)
                add(c["x"] + (ring + more) * math.sin(r), c["z"] + (ring + more) * math.cos(r), a + 180, more + (2 if side_by_side(blob) is not None else 0))
    return [s for _, s in sorted(out, key=lambda x: x[0])]


def sniffing(p, me):
    """The place for a sniff: near, on the side she comes from, so that nobody finds a nose in the face when they come back. Somebody who lies: beyond the top of the head, and not on them."""
    a = math.radians(p["crown"] if p.get("crown") is not None else bearing(p["pos"], me))
    return {"x": p["pos"]["x"] + SNIFF * math.sin(a), "y": p["pos"]["y"], "z": p["pos"]["z"] + SNIFF * math.cos(a), "yaw": math.degrees(a) + 180}


def pick(all_, me, visited, sniffed, now, chance=random.random):
    """Whom she is curious about: ("join", group), ("sniff", person) or None. visited: {id: when}; sniffed: the same."""
    out = []
    for blob in all_:
        those = [p for p in blob if open_to(p)]
        if among(me, blob) and those:
            continue
        far = min(flat(me, p["pos"]) for p in blob) if all(p["part"] is None for p in blob) else 30
        if those and not private(blob):
            fresh = [p for p in those if now - visited.get(p["id"], 0) > AGAIN]
            if not fresh:
                continue
            new = sum(p["id"] not in visited for p in those)
            out.append((1 + .5 * min(new, 3) + .7 * any(p.get("host") for p in those) + .5 * any(p.get("friend") for p in those) + .4 * (2 <= len(blob) <= MIDDLE) - .02 * min(far, 60) + 1.2 * chance(), "join", blob))
        elif not those:  # nobody there is awake, and there may be several: people sleep side by side
            gone = [p for p in blob if not p.get("here", True) and p.get("mood") not in LET and not p.get("cruel") and p["part"] is None and now - sniffed.get(p["id"], 0) > SNIFFS]
            if gone:
                out.append((.4 - .02 * min(far, 60) + 1.2 * chance(), "sniff", min(gone, key=lambda p: flat(me, p["pos"]))))
    best = max(out, key=lambda x: x[0], default=None)
    return best and best[1:]


def named(blob, most=5):
    names = [p["name"] for p in blob]
    return ", ".join(names[:most]) + (f" и ещё {len(names) - most}" if len(names) > most else "")


def size(n):
    return "один" if n == 1 else "маленькая группа" if n <= SMALL else "средняя группа" if n <= MIDDLE else "большая группа"


STATES = {"busy": "занят", "away": "отошёл", "invisible": "невидимый", "sociable": "общительный"}


def listed(folk, me):
    """For /группы in the console."""
    lines = []
    for blob in blobs(folk):
        far = min(flat(me, p["pos"]) for p in blob)
        what = ["я здесь" if among(me, blob) else f"{far:.0f} м" if blob[0]["part"] is None else "в другой части мира"]
        what += ["может быть, говорят вдвоём"] * private(blob) + ["смотрят в одну сторону"] * (side_by_side(blob) is not None)
        who = "; ".join(p["name"] + (f" ({s})" if (s := ", ".join(filter(None, (STATES.get(p.get("mood")), afk.said(p["afk"]) if p.get("afk") else "")))) else "") for p in blob)
        lines.append(f"  {size(len(blob)):<17}{len(blob):>2}  {', '.join(what)}: {who}")
    return "\n".join(lines) or "  никого"


def card(folk, me, text):
    """What she should know when somebody asks who stands with whom."""
    if not ASKS.search(text or "") or len(folk) < 2:
        return ""
    out = []
    for blob in blobs(folk)[:8]:
        far = min(flat(me, p["pos"]) for p in blob)
        out.append((f"{named(blob)}: " + ("одна группа" if len(blob) > 1 else "сам по себе") + (", ты стоишь с ними" if among(me, blob) else f", в {far:.0f} м от тебя" if blob[0]["part"] is None else ", в другой части мира")))
    return character.me.gender("Кто с кем сейчас стоит, видит программа: " + "; ".join(out) + ".\n")
