"""Her own movements in the world: walking to a place instead of teleporting there, waving a paw, sniffing. For both kinds of bodies.

A user of Resonite walks with the legs Resonite gives everybody: the mod presses the keys, so to speak (user_walk, user_wave). Her other body, a thing the program has built, glides along the same way while its own animation moves the legs (slot_glide, body.Body.walk).
An older mod knows none of this. Then all of it says no, and the caller teleports as before."""
import json, math, random, re, time

from trouble import trouble

SPEED, PACE = 1.5, .75  # metres a second; her small legs take shorter steps
FAR = 30              # metres: farther than that nobody walks
BODY, NEAR = .3, .6   # metres: how wide she is on each side; how near to people she passes
KNEE, CHEST = .45, 1.1  # metres above the ground: there the way has to be free
SAMPLE, STEEP = .6, .5  # metres between two looks at the ground; and how much higher or lower the next one may be
COMMAND = "/группы", "/кучки", "/groups"
ASKS = re.compile(r"\b(?:групп(?:а|ы|ок|ах|у)|кучк\w*|компани(?:я|и|й|ю|ях)|кто с кем|стоит один|стоят одни|в одиночестве|groups?|who (?:is|stands?) with whom|(?:stands?|standing) alone)\b", re.I)
LEFT, RIGHT, BOTH = HANDS = "left", "right", "both"
WAVE = 2.6            # seconds
# «помаши лапкой», "wave your left paw"; not «не маши»
WAVES = re.compile(r"\b(?:(?:по|за)?ма(?:ши|шите|шешь|хай|хайте)|(?:по|за)махать|(?:по|вз)?махни(?:те)?)\b(?! (?:вентилятор|молот|на (?:это|вс[её]|него|не[её]|них))\w*)|^\W*(?:(?:ok|okay|now|hey|hi|well|good|fine|so|and|then|please)\W+)*(?:\w+\W+)?(?:please )?wave\b|\b(?:can|could|will|would) you (?:please )?wave\b|\bwave (?:your|a|the|to|at|with|me|us|him|her|them|hi|hello)\b", re.I)
NOT = re.compile(r"\bне (?:надо |нужно )?(?:по|за)?ма(?:ши|хай|хать)|\b(?:don'?t|do not|stop|never) wav", re.I)
SIDE = {LEFT: re.compile(r"\bлев(?:ой|ую|ая|ою)\b|\bleft\b", re.I), RIGHT: re.compile(r"\bправ(?:ой|ую|ая|ою)\b|\bright\b", re.I)}
ACT = re.compile(r"\*[^*\n]{0,60}\b(?:маш(?:у|ет|ем|ут)|помах\w+|замах\w+|wav(?:es?|ing))\b[^*\n]{0,60}\*", re.I)  # her own words between two stars
ON_FOOT = re.compile(r"\b(?:пешком|ножками|на лапках|своими (?:ногами|лапками)|on foot|walk(?:ing)?)\b|\b(?:подойди(?:те)?|иди|пройди(?:сь)?|come|step) (?:пешком )?(?:(?:over|up) )?(?:сюда|ко? (?:мне|нам)|here|(?:to )?(?:me|us))\b", re.I)


def handed(home):
    """Which paw she is used to: "left", "right" or "both", from "hand" in the config.json of this character, where F4 writes it, or in character.json."""
    for file in ("config.json", "character.json"):
        try:
            if (one := json.loads((home / file).read_text()).get("hand")) in HANDS:
                return one
        except (OSError, ValueError, AttributeError, TypeError):
            pass
    return BOTH


TITLES = {LEFT: "левша", RIGHT: "правша", BOTH: "обе одинаково"}


def turn(home, hand):
    """From now on this paw, also while awake: into the config.json of the character. Returns it."""
    file = home / "config.json"
    own = json.loads(file.read_text()) if file.exists() else {}
    new = file.with_name(file.name + ".tmp")
    new.write_text(json.dumps({**own, "hand": hand}, ensure_ascii=False, indent=2) + "\n")
    new.replace(file)
    return hand


NEAR_HAND = re.compile(r"\bлевш|\bправш|\bамбидекстр|\bлап(?:ой|ами|кой|ками)\b|\bкакой рукой|left-?\s?handed|right-?\s?handed|ambidext|which (?:paw|hand)", re.I)
CARDS = {"ru": {LEFT: "Ты левша: машешь и берёшь левой лапой.", RIGHT: "Ты правша: машешь и берёшь правой лапой.", BOTH: "Ты одинаково владеешь обеими лапами, ты амбидекстр: какой помахать, выбираешь по настроению."},
         "en": {LEFT: "You are left-handed: you wave and take things with your left paw.", RIGHT: "You are right-handed: you wave and take things with your right paw.", BOTH: "You are ambidextrous, at home with both paws: which one you wave depends on how you feel."}}


def card(hand, lang):
    """For her prompt, only when paws are talked of."""
    return CARDS["en" if lang == "en" else "ru"][hand] + "\n"


def paw(hand, last=None, chance=random.random):
    """The paw for this wave. Whoever is at home with both takes either, as it feels: a little rather the other one than before."""
    if hand != BOTH:
        return hand
    if last in (LEFT, RIGHT):
        return (RIGHT if last == LEFT else LEFT) if chance() < .6 else last
    return LEFT if chance() < .5 else RIGHT


def deed(text):
    """What she writes between two stars when she waves, or ""."""
    return found[0] if (found := ACT.search(text or "")) else ""


def side(text):
    """The paw that is named here; without one, whichever she likes."""
    return next((s for s, r in SIDE.items() if r.search(text)), BOTH)


def asked(text):
    """Whether these words ask for a wave: "left", "right", "both" (whichever she likes), or None."""
    if len(text or "") > 120 or not WAVES.search(text) or NOT.search(text) or re.search(r"\b(?:как|почему|зачем|умеешь|можешь ли|how|why)\b", text, re.I):
        return None
    return side(text)


def _hits(call, rays):
    """What each ray meets first, in metres, people and herself left out. rays: [(origin, direction, how far)]."""
    out = []
    for o, d, far in rays:
        hits = call("raycast", origin=o, direction=d, maxDistance=far)["hits"]
        out.append(min((h["distance"] for h in hits if "/User " not in h.get("path", "") and " Body" not in h.get("path", "") and " Spirit" not in h.get("path", "")), default=None))
    return out


def free(call, a, b, people=(), thin=False):
    """Whether one can walk straight from a to b, both on the ground: no wall at the knee or the chest, and nobody in the way."""
    dx, dz, far = b["x"] - a["x"], b["z"] - a["z"], math.hypot(b["x"] - a["x"], b["z"] - a["z"])
    if far < .05:
        return True
    ux, uz = dx / far, dz / far
    for p in people:
        t = max(0, min(far, (p["x"] - a["x"]) * ux + (p["z"] - a["z"]) * uz))
        near = math.hypot(a["x"] + ux * t - p["x"], a["z"] + uz * t - p["z"])
        if near < min(NEAR, .95 * math.hypot(a["x"] - p["x"], a["z"] - p["z"]), .95 * math.hypot(b["x"] - p["x"], b["z"] - p["z"])):
            return False
    rise = (b["y"] - a["y"]) / far
    rays = [({"x": a["x"] + uz * s, "y": a["y"] + h, "z": a["z"] - ux * s}, {"x": ux, "y": rise, "z": uz}, far + BODY) for h in ((CHEST,) if thin else (CHEST, KNEE)) for s in ((0,) if thin else (0, BODY, -BODY))]
    return all(h is None for h in _hits(call, rays))


def floor(call, a, b):
    """The ground from a to b, as points, or None where it breaks off or goes up like a wall."""
    n = max(1, math.ceil(math.hypot(b["x"] - a["x"], b["z"] - a["z"]) / SAMPLE))
    y, out = a["y"], []
    for i in range(1, n + 1):
        x, z = a["x"] + (b["x"] - a["x"]) * i / n, a["z"] + (b["z"] - a["z"]) * i / n
        hits = call("raycast", origin={"x": x, "y": y + 1.1, "z": z}, direction={"x": 0, "y": -1, "z": 0}, maxDistance=2.6)["hits"]
        on = [h["point"]["y"] for h in hits if h["normal"]["y"] > .6 and "/User " not in h.get("path", "") and " Body" not in h.get("path", "")]
        if not on or abs(on[0] - y) > STEEP:
            return None
        y = on[0]
        out.append({"x": x, "y": y, "z": z})
    return out


def way(call, a, b, people=()):
    """The points from a to b, on the ground: straight, or around one corner. None: there is no such way, or it is too far."""
    far = math.hypot(b["x"] - a["x"], b["z"] - a["z"])
    if far > FAR:
        return None
    if free(call, a, b, people) and (on := floor(call, a, b)):
        return on
    mx, mz, ux, uz = (a["x"] + b["x"]) / 2, (a["z"] + b["z"]) / 2, (b["x"] - a["x"]) / max(far, .01), (b["z"] - a["z"]) / max(far, .01)
    corners = [{"x": mx + uz * s + ux * t * far, "y": (a["y"] + b["y"]) / 2, "z": mz - ux * s + uz * t * far} for s in (1.2, -1.2, 2.5, -2.5, 4.5, -4.5) for t in (0, -.3, .3)]
    corners.sort(key=lambda c: math.hypot(c["x"] - a["x"], c["z"] - a["z"]) + math.hypot(c["x"] - b["x"], c["z"] - b["z"]))
    for c in corners:
        if free(call, a, c, people, True) and free(call, c, b, people, True) and free(call, a, c, people) and free(call, c, b, people):
            if (one := floor(call, a, c)) and (two := floor(call, one[-1], b)):
                return one + two
    return None


def corners(points, a):
    """Only the points where the way bends: a user needs no others."""
    out, was = [], a
    for p, q in zip(points, points[1:]):
        if abs((p["x"] - was["x"]) * (q["z"] - p["z"]) - (p["z"] - was["z"]) * (q["x"] - p["x"])) > .02:
            out.append(p)
        was = p
    return [*out, points[-1]]


def heading(a, b):
    return math.degrees(math.atan2(b["x"] - a["x"], b["z"] - a["z"]))


def go(w, body, stand, a, points, stop=lambda: False, speed=SPEED):
    """Walks there and waits until she has arrived. a: where she stands. stop: whether something has come up. Returns "there", "stopped", "stuck", or None if this mod cannot do it."""
    real, where = body.user, lambda: w.call("get_slot_transform", id=stand)["global"]
    base = None if real else where()["rotation"]
    looks = heading(a, points[min(1, len(points) - 1)])
    ask = (lambda **a: w.call("user_walk", **a)) if real else (lambda **a: w.call("slot_glide", id=stand, **a))
    try:
        body.look_along(looks, base)
        if real:
            ask(points=corners(points, a), speed=speed)
        else:
            ask(points=points, speed=speed * PACE)
    except Exception as e:
        if getattr(w, "lost", None):
            raise
        trouble("шаги, этот мод ещё не умеет ходить:", e)
        return None
    end = time.time() + 6 + 3 * len(points) * SAMPLE / speed
    try:
        if not real:
            body.walk(True)
        while time.time() < end:
            time.sleep(.2)
            state = ask()["state"]
            if state not in ("walking", "moving"):
                return state
            if stop():
                break
            here = where()["position"]
            far = lambda p: math.hypot(p["x"] - here["x"], p["z"] - here["z"])
            aim = points[min(min(range(len(points)), key=lambda i: far(points[i])) + 2, len(points) - 1)]
            if far(aim) > .4 and abs((heading(here, aim) - looks + 180) % 360 - 180) > 12:
                looks = heading(here, aim)
                body.look_along(looks, base)
        ask(stop=True)
        return "stopped" if time.time() < end else "stuck"
    finally:
        if not real:
            body.walk(False)
