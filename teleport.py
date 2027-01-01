"""«Телепортируйся к ёлке»: she is there at once, with a flash of light, see flash.py. Everybody may ask, as everybody may carry her.

The places are those people have shown her, see places.py. Two she knows without being shown: where new guests appear («на спавн», also by the names it has in world/*.md), and whoever calls her («ко мне»).
The program does it before she answers, so that she never only says so. What is not known is said openly; she stays, and asks to be shown the place.
The words are understood in both languages here, for keeper.py uses this module for the Contacts tab, where nobody has chosen a language."""
import math, random, re, time
import homeworld
from dictionary import alike, plain, tokens

HERE, ANY, SPAWN = "(here)", "(any)", {"place": "спавн", "phrase": "на спавне, где появляются гости"}
LONG = 200  # letters: a command is short
SKY = 200  # metres: so far below somebody's feet the ground is looked for
ABOVE, DEEP = .3, 3  # metres: from so high over a place the ground under it is looked for, so far down
HEAD = 1.5  # metres: so high above the ground a place usually is, for it is where somebody's head was
FALLS, WATCH = 1, 4  # metres he may sink before he is put back: a part of the world may be there only when somebody is; seconds this is watched
GO = re.compile(r"(?:^\W*(?:\w+\W+)?телепорт(?= (?:ко?|на|в|сюда|домой)\b(?: \w+){0,2}\W*$)|\b(?:по)?тел[еи]п[оа]ртируй(?= (?:себя )?(?:ко?|сюда)\b)(?: себя)?)|\b(?:(?:по)?тел[еи]п[оа]рт(?:ируй(?:ся|тесь)|ируемся|нись)|телепнись|тпшнись|перенесись|переместись)\b|(?P<weak>\b(?:(?:можешь|сможешь|попробуй|давай|тебе надо|тебе нужно)\b[^.?!]{0,25}\bтелепортироваться|тп|teleport(?: yourself)?|tp)\b)", re.I)
NOT = re.compile(r"\bне (?:\w+ )?(?:(?:по)?тел[еи]п|перен|перем|тп)|\b(?:don'?t|do not|never|how|did|i|we|he|she|they|to)\b(?: \w+)? (?:teleport|tp)\b", re.I)
POLITE = re.compile(r"\b(?:пожалуйста|плиз|плз|сейчас|скорее|быстро|давай|please|(?:right )?now|quickly)\b|[()«»\"]", re.I)
FRO = re.compile(r"[\s,:-]*(?:пару раз |немного |чуть-чуть |a bit )?(?:туда(?:[\s,-]+| и | а потом )(?:сюда|обратно|назад)|back and forth|there and back|here and there)\b", re.I)
WAS, ASIDE = "на прежнее место", ("вправо на 4 метра", "влево на 4 метра", "дальше на 4 метра", "ближе на 2 метра")  # where there is room for it
ME = re.compile(r"(?:(?:обратно|назад|back) )?(?:ко? (?:мне|нам)|сюда|рядом со? (?:мной|нами)|(?:over )?to (?:me|us)|(?:over )?here|next to (?:me|us))\b", re.I)
PREP = "на", "в", "во", "к", "ко", "под", "за", "до", "у", "около", "возле", "внутрь", "со", "с", "to", "into", "onto", "at", "in", "on", "near", "by", "of", "behind", "under"
TO = re.compile(r"(?:(?:обратно|назад|прямо|куда-нибудь|back|over|straight|рядом|next)\s+)*(?:" + "|".join(PREP[:-3]) + r"|behind|under)\s+(?:(?:the|our|my|a)\s+)?", re.I)


# «влево на пару метров»: a way instead of a place. Left and right are those of whoever says it and looks at her, unless they say «от себя»; forward and back are her own
WAYS = (("left", re.compile(r"\b(?:в?лево|налево|левее|left)\b", re.I)), ("right", re.compile(r"\b(?:в?право|направо|правее|right)\b", re.I)), ("back", re.compile(r"\b(?:назад|back(?:wards?)?)\b", re.I)), ("ahead", re.compile(r"\b(?:впер[её]д|прямо|forwards?|ahead|straight)\b", re.I)),
        ("near", re.compile(r"\b(?:(?:по)?ближе|closer|nearer)\b", re.I)), ("away", re.compile(r"\b(?:(?:по)?дальше|в сторону|further|farther|away|aside)\b", re.I)))
# as a compass says it: north is where Z grows, east where X grows; the longer names first
POLES = {"north-east": 45, "south-east": 135, "south-west": 225, "north-west": 315, "north": 0, "east": 90, "south": 180, "west": 270}
WAYS += (("north-east", re.compile(r"\bсеверо-?\s?восток\b|\bnorth-?\s?east\b", re.I)), ("south-east", re.compile(r"\bюго-?\s?восток\b|\bsouth-?\s?east\b", re.I)), ("south-west", re.compile(r"\bюго-?\s?запад\b|\bsouth-?\s?west\b", re.I)), ("north-west", re.compile(r"\bсеверо-?\s?запад\b|\bnorth-?\s?west\b", re.I)), ("north", re.compile(r"\bсевер\b|\bnorth\b", re.I)), ("east", re.compile(r"\bвосток\b|\beast\b", re.I)), ("south", re.compile(r"\bюг\b|\bsouth\b", re.I)), ("west", re.compile(r"\bзапад\b|\bwest\b", re.I)))
OWN = re.compile(r"\b(?:от себя|от тебя|тво\w+|сво\w+|your)\b", re.I)
MUCH = tuple((re.compile(rf"\b(?:{r})\b", re.I), n) for r, n in ((r"полметра|half a met(?:er|re)", .5), (r"полтора|one and a half", 1.5), (r"пар[аыу]|дв[ае]|двух|two|couple", 2), (r"три|тр[её]х|three|несколько|a few|several", 3), (r"четыре|четыр[её]х|four", 4), (r"пять|пяти|five", 5), (r"шесть|шести|six", 6), (r"семь|семи|seven", 7), (r"восемь|восьми|eight", 8),
        (r"девять|девяти|nine", 9), (r"десять|десяти|десяток|ten", 10), (r"пятнадцать|fifteen", 15), (r"двадцать|twenty", 20), (r"чуть|чуть-чуть|немно\w+|капельку|a (?:bit|little)|slightly", 1), (r"метр|метра|один|одного|one|a met(?:er|re)", 1)))
SMALL = re.compile(r"\b(?:на|в|во|и|to|the|by|and|a|of|от|метр\w*|met(?:er|re)s?|m|м|ещё|еще|потом|then|\d+(?:[.,]\d+)?)\b", re.I)  # what may stand beside it
STEP = re.compile(r"\bшаг\w*|\bsteps?\b", re.I)
SOMEWHERE = re.compile(r"\b(?:куда-нибудь|куда угодно|куда хочешь|в случайное место|any\s?where|somewhere|wherever)\b", re.I)
USUAL, FARTHEST, LEAST = 2, 50, .5  # metres, when it was not said how far; at most; and what is not worth a jump
DEPTH = 40  # slots in slots, at most
SEES = 15  # metres: so near she arrives with her face to whoever has asked
WALL = .45  # metres kept from a wall


def ways(goal):
    """[(which way, metres)] if a way is meant and not a place, else []. «Влево на два метра и вперёд на метр» are two."""
    met = []
    for a, b, way in sorted((m.start(), m.end(), way) for way, rule in reversed(WAYS) for m in rule.finditer(goal)):
        if met and a < met[-1][1]:  # «северо-восток» is one way, not two
            met[-1] = max(met[-1], (a, b, way), key=lambda x: x[1] - x[0])
        else:
            met.append((a, b, way))
    if not met or re.search(r"\b(?:от|of|from)\s+(?!себя|тебя|you)\w", goal, re.I):
        return []  # «слева от ёлки»
    out, before = [], bool(metres(goal[:met[0][0]]))  # «два метра на север и метр влево»: the number stands before each way, else after it
    for n, (a, b, way) in enumerate(met):
        parts = goal[b:met[n + 1][0] if n + 1 < len(met) else None], goal[met[n - 1][1] if n else 0:a]
        far = next((d for p in (parts[::-1] if before else parts) if (d := metres(p))), USUAL)
        out.append((way, min(far, FARTHEST)))
    left = goal
    for rule in (*(r for _, r in WAYS), *(r for r, _ in MUCH), STEP, OWN, SMALL):
        left = rule.sub(" ", left)
    return [] if re.search(r"\w{3}", left) else out  # «на левый берег», «back to the tree»: something else is meant


def metres(words):
    """How far these words say, or None."""
    n = (m := re.search(r"\d+(?:[.,]\d+)?", words)) and float(m[0].replace(",", ".")) or next((n for rule, n in MUCH if rule.search(words)), None)
    return n and n * .7 if STEP.search(words) else n


def walk(call, goal, me, look, eye=None):
    """Where a way ends: (the place on the ground or None, "" or "wall" or "hole"). me: where she stands; look: which way, in degrees; eye: where whoever says it is, or None."""
    x, z, seen = me["x"], me["z"], look + 180  # as if somebody stood before her
    if eye and math.hypot(me["x"] - eye["x"], me["z"] - eye["z"]) > .3:
        seen = math.degrees(math.atan2(me["x"] - eye["x"], me["z"] - eye["z"]))
    side, note = look if OWN.search(goal) else seen, ""
    for way, far in ways(goal):
        a = math.radians({"left": side - 90, "right": side + 90, "ahead": look, "back": look + 180, "near": seen + 180, "away": seen, **POLES}[way])
        if way == "near" and eye:
            far = min(far, max(0, math.hypot(x - eye["x"], z - eye["z"]) - 1))  # not into their face
        dx, dz = math.sin(a), math.cos(a)
        hits = call("raycast", origin={"x": x, "y": me["y"] + 1, "z": z}, direction={"x": dx, "y": 0, "z": dz}, maxDistance=far + WALL)["hits"]
        free = [math.hypot(h["point"]["x"] - x, h["point"]["z"] - z) for h in hits if "/User " not in h.get("path", "") and " Spirit" not in h.get("path", "")]
        if free and min(free) - WALL < far:
            far, note = max(0, min(free) - WALL), "wall"
        x, z = x + dx * far, z + dz * far
    if math.hypot(x - me["x"], z - me["z"]) < LEAST:
        return None, note or "wall"
    on = ground(call, {"x": x, "y": me["y"] + 1, "z": z})
    return (on, note) if on["y"] is not None else (None, "hole")


def walked(goal, note, done):
    """What she should know after that."""
    if not done:
        return "Тебя просят телепортироваться: «" + goal + "», но " + ("там стена или что-то стоит" if note == "wall" else "там нет пола, ты бы провалилась") + ". Ты остаёшься, где была. Скажи это коротко.\n"
    return "Программа только что телепортировала тебя, как просили: «" + goal + "». " + ("Дальше стена, поэтому получилось ближе. " if note else "") + "Ты уже на новом месте. Скажи об этом одной короткой живой фразой.\n"


def asked(text):
    """Where she shall go: a name as it was said, HERE, or "" if it was not said where. None: these words are no such wish."""
    if len(text) > LONG or not (m := GO.search(text)) or NOT.search(text):
        return None
    rest = " ".join(POLITE.sub(" ", re.split(r"[.!?;\n]", text[m.end():])[0]).split()).strip(" ,:-")
    if ways(rest.split(",")[0]):
        return rest.split(",")[0].strip()
    if SOMEWHERE.match(rest):
        return ANY
    if ME.match(rest):
        return HERE
    to = TO.match(rest + " ")
    goal = rest[to.end():].split(",")[0].strip() if to else "" if m["weak"] else rest.split(",")[0].strip()
    if not goal and (m["weak"] or text.rstrip(" )").endswith("?")):
        return None  # «ты умеешь телепортироваться?»
    return goal


def fro(text):
    """«Телепортируйся туда-сюда»: whether a jump aside and back is meant, only to see it."""
    return len(text) <= LONG and not NOT.search(text) and any(FRO.match(re.split(r"[.!?;\n]", text[m.end():])[0]) for m in GO.finditer(text))


def begins():
    """The names of the place where new guests appear."""
    out = {"спавн", "респавн", "старт", "начало", "spawn", "start"}
    for lang in ("ru", "en"):
        for _, words, _ in homeworld.read(lang)[1]:
            if {"спавн", "spawn"} & set(words):
                out |= {w.lstrip("=") for w in words}
    return out


def find(goal, known):
    """The place that is meant, SPAWN, or None. What is named first counts: «к зеркалу на старом острове» is the mirror and not the island."""
    if goal == ANY:
        return random.choice([*known, SPAWN])
    said = [plain(t) for t in tokens(goal)]
    if not said:
        return None
    first = lambda words: words[:next((i for i, t in enumerate(words) if i and t in PREP), len(words))]
    head, start = first(said), begins()
    spawns = lambda t: any(alike(t, s) for s in start)
    named = []
    for x in known:
        name = [plain(t) for t in tokens(x["place"])]
        named += [(i, -len(name), x) for i in range(len(head)) if name and len(said[i:]) >= len(name) and all(map(alike, name, said[i:])) and not (i and spawns(head[0]))]
    if named:
        return min(named, key=lambda n: n[:2])[2]
    if all(spawns(t) for t in head):
        return SPAWN
    some = []
    for x in known:  # a part of the name: «к палаткам» for "the first tents"; the spawn of another part of the world only by all its words
        name = [plain(t) for t in tokens(x["place"])]
        hits = sum(any(alike(t, n) for n in first(name)) for t in head if len(t) >= 3)
        if hits and (hits == len(head) or not spawns(head[0])):
            more = [plain(t) for t in tokens(f"{x['place']} {x.get('phrase', '')} {x.get('about', '')}")]
            some.append((hits, sum(any(alike(t, n) for n in more) for t in said[len(head):] if len(t) >= 4), x))
    return max(some, key=lambda s: s[:2])[2] if some else None


def start(call):
    """Where new guests appear in this world, {"x", "y", "z"}, or None."""
    for m in call("find_components", rootId="Root", typePattern="^CommonSpawnArea$", limit=9)["matches"]:
        at = call("get_component", id=m["id"])["slot"]["$ref"] if not m.get("slot") else m["slot"].get("$ref", m["slot"]) if isinstance(m["slot"], dict) else m["slot"]
        if call("reflect_get", target=at, path="IsActive")["value"]:
            return call("get_slot_transform", id=at)["global"]["position"]
    return None


def ground(call, at):
    """The same place, but on the ground."""
    hits = call("raycast", origin={**{k: at[k] for k in "xz"}, "y": at["y"] + ABOVE}, direction={"x": 0, "y": -1, "z": 0}, maxDistance=DEEP + ABOVE)["hits"]
    return {"x": at["x"], "y": next((h["point"]["y"] for h in hits if h["normal"]["y"] > .6 and "/User " not in h.get("path", "")), None), "z": at["z"]}


def aloft(call, u):
    """How many metres of air are under the feet of this user, or 0: on the ground, on something, or no ground was found."""
    foot, head = call("get_slot_transform", id=u["rootSlot"]["$ref"])["global"]["position"], u["headPosition"]
    hits = call("raycast", origin={"x": head["x"], "y": foot["y"] + .3, "z": head["z"]}, direction={"x": 0, "y": -1, "z": 0}, maxDistance=SKY)["hits"]
    return max(0, foot["y"] - max((h["point"]["y"] for h in hits if h["normal"]["y"] > .6 and "/User " not in h.get("path", "")), default=foot["y"]))


def place(call, x):
    """Where to stand for a place: on the ground under it. When that part of the world is switched off as long as nobody is there, no ground is found, and it is reckoned."""
    at = start(call) if x is SPAWN else {k: x[k] for k in "xyz"}
    if not at:
        return None
    on = ground(call, at)
    return on if on["y"] is not None else {**at, "y": at["y"] - (0 if x is SPAWN else HEAD)}


def same(t):
    """Whether something stands in the world as in its own parent, t: get_slot_transform. Some worlds keep their visitors in a turned or moved slot."""
    a, b = t.get("local") or {}, t["global"]
    if any(abs(a["position"][k] - b["position"][k]) > .01 for k in "xyz"):
        return False
    p, q = a.get("rotation"), b.get("rotation")
    return not p or not q or abs(sum(p[k] * q[k] for k in "xyzw")) > .99999


def held(call, body):
    """Whether a hand holds this body, or a chair."""
    there = call("get_slot", id=call("get_slot", id=body, depth=0)["parent"], depth=0)
    return there.get("name") == "Holder" or any(c["type"] == "AvatarAnchor" for c in there.get("components") or [])


def put(body, plain, **where):
    """What moves a body to a place in the world, as steps for run_batch: position, rotation. plain: see same()."""
    if plain:
        return [{"tool": "update_slot", "args": {"id": body, **where}}]
    return [{"tool": "reflect_set", "args": {"target": body, "path": "Global" + k.capitalize(), "value": v}} for k, v in where.items()]


# Some worlds have parts (zones), and each Resonite switches off those its own user is not in. Whoever hangs in such a part is seen only by people in the same one, wherever he stands: Morning Café, 2026-12-30.

def chain(call, i):
    """The slot and all it hangs in: [(id, name, active)]."""
    out = []
    while i and len(out) < DEPTH:
        s = call("get_slot", id=i, depth=0)
        out.append((i, s.get("name"), s.get("active", True)))
        i = s.get("parent")
    return out


def hidden(call, person):
    """The part of the world this person is in, when it is switched off here, or None."""
    return next((i for i, _, on in reversed(chain(call, person)) if not on), None)


def apart(call, one, other):
    """The name of the part of the world the other person is in, when these two are not in the same one, or "". Parts are what gets switched off, see above."""
    a, b = chain(call, one)[::-1], chain(call, other)[::-1]
    n = next((n for n, (x, y) in enumerate(zip(a, b)) if x[0] != y[0]), 0)
    return re.sub(r"<[^>]*>|[«»\"\[\]{}\n]", "", b[n][1] or "").strip()[:40] or "без названия" if n and not all(on for _, _, on in a[n:] + b[n:]) else ""


def parts(call, body):
    """The other parts, switched off here: built like the one he hangs in, in a slot beside it."""
    up = chain(call, body)
    for (_, name, _), (mine, _, _), (above, _, _) in zip(up[1:], up[2:], up[3:]):
        for beside in call("ls", id=above).get("children", ())[:DEPTH]:
            if beside["id"] != mine:
                yield from (s["id"] for s in call("ls", id=beside["id"]).get("children", ()) if s.get("name") == name and not s.get("active", True))


def enter(call, body, part):
    """He goes into this part and stays where he stands, as big as he is. Returns whether it is switched on then."""
    t = call("get_slot_transform", id=body)["global"]
    call("run_batch", ops=[{"tool": "update_slot", "args": {"id": body, "parentId": part}},
                           *({"tool": "reflect_set", "args": {"target": body, "path": "Global" + k.capitalize(), "value": t[k]}} for k in ("scale", "position", "rotation"))])
    for _ in range(15):
        if call("reflect_get", target=part, path="IsActive")["value"]:
            return True
        time.sleep(.2)
    return False


def reach(call, body, person=None, at=None):
    """Before a jump to a person (the slot of that user) or to a place: goes into their part of the world, if it is another one. Returns whether he has changed."""
    if person:
        return bool(part := hidden(call, person)) and enter(call, body, part)
    if not at or ground(call, at)["y"] is not None:
        return False
    home = call("get_slot", id=body, depth=0).get("parent")
    for part in list(parts(call, body)):
        if enter(call, body, part) and ground(call, at)["y"] is not None:
            return True
        enter(call, body, home)
    return False


def hold(call, body, at, awake=lambda: True):
    """Watches a user for some seconds after the jump: where the ground comes a moment later than he does, he would fall."""
    end, back = time.time() + WATCH, 0
    while time.time() < end and awake():
        time.sleep(.25)
        t = call("get_slot_transform", id=body)
        if t["global"]["position"]["y"] < at["y"] - FALLS:
            on = ground(call, at)
            at = on if on["y"] is not None else at
            call("run_batch", ops=put(body, same(t), position={**at, "y": at["y"] + .05}))
            back += 1
    return back


def told(goal, x, known):
    """What she should know for her answer. x: where she is now, or None."""
    if x == HERE:
        return "Программа только что телепортировала тебя, как просили: ты теперь рядом с тем, кто тебя позвал. Скажи об этом одной короткой живой фразой.\n"
    if x:
        return f"Программа только что телепортировала тебя, как просили: ты теперь {x['phrase'] or x['place']}. Скажи об этом одной короткой живой фразой.\n"
    names = ", ".join(f"«{k['place']}»" for k in known[-12:])
    return ((f"Тебя просят телепортироваться, но место «{goal}» тебе ещё никто не показал, поэтому ты остаёшься здесь. Скажи это честно и попроси показать его: пусть человек встанет там и скажет, например: «я сейчас у ёлки, запомни это место»." if goal else
             "Тебя просят телепортироваться, но не сказали куда. Спроси куда.") + (f" Ты знаешь такие места: {names}, и ещё спавн." if names else " Пока ты знаешь только спавн.") + "\n")


HELD = "Тебя просят телепортироваться, но тебя сейчас держат на руках или ты сидишь, поэтому не получится. Скажи, что сначала тебя надо поставить.\n"
