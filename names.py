"""The name of a character, and another one that the host gives: how it is asked for in either language, its Russian forms, its Latin letters, and how it goes into the texts of the character.

The files of a character stay as they were written. A new name stands in the character's own config.json, "renamed": {"name", "latin", "cases": [who, of, to, whom, by], "at": the day, "was": [the names before]},
and character.Character lays it over what it reads. So the old name can come back, and an update of the files takes nothing away. The dialogue about it: newname.py."""
import re

SWITCH = "/имя", "/name"  # typed in the console
RETURN = "назад", "back", "вернуть", "первое"
WORD = r"[^\W\d_][\w'’-]{1,23}"
RU = (r"у тебя (?:теперь |отныне )?(?:будет )?новое имя|тво[её] новое имя(?: теперь)?|(?:теперь|отныне)(?: у тебя)? тво[её] имя|тво[её] имя (?:теперь|отныне)|(?:теперь|отныне) тебя (?:зовут|будут звать)|тебя (?:теперь|отныне) (?:зовут|будут звать)"
      r"|(?P<to>(?<!не )(?:переименовываю|переименую|переименуем) тебя (?:в|на)|(?:смени|поменяй|измени)(?: сво[её])? имя на|переименуйся в)")
EN = (r"you(?:'ve| have)? (?:now )?(?:got |have )?a new name(?: now)?(?: is)?|your new name(?: is| will be)?(?: now)?|your name is now|(?:from now on|now),? your name is|(?:from now on|now),? you(?:'re| are) called|you(?:'re| are) (?:now|from now on) called"
      r"|(?<!not )(?<!n't )rename you(?: to)?|i(?:'m| am) renaming you(?: to)?|(?<!not )(?<!n't )change your name to")
ASK = re.compile(rf"\b(?:{RU}|{EN})\b\s*[:,—–-]?\s*(?:это |is )?(?:[«\"“„'](?P<quoted>[^»\"”“']{{2,40}})[»\"”“']|(?P<bare>{WORD}(?: {WORD})?))", re.I)
BACK = re.compile(r"\bверни(?:сь)?(?: себе| к)? (?:сво[её]му? )?(?:стар|прежн|настоящ|перв)\w+ им(?:я|ени)\b|\b(?:take|have|get) (?:back )?your (?:old|real|first|former) name(?: back)?\b|\bgo back to your (?:old|real|first|former) name\b", re.I)
NONE = set("""какое какой какая как что кто когда если пока не уже ещё еще же бы это то так или и а но для от на в придумаем придумай будет скоро вот там тут теперь очень красивое хорошее другое новое
a an the not what how when if for from on in it is that this and or but yet soon now very nice good new another something""".split())
LETTERS = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя", "a b v g d e yo zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya".split()))


def valid(name):
    """A name goes into prompts, into a tag above the head and into the settings: letters, with single spaces, hyphens or apostrophes between, digits at the end."""
    return bool(2 <= len(name) <= 24 and re.fullmatch(r"[^\W\d_]+(?:[ '’-][^\W\d_]+)*[ -]?\d{0,4}", name))


def tidy(name):
    name = " ".join(name.split())
    return name[:1].upper() + name[1:]


def wanted(text):
    """The new name somebody gives in these words, "" if the old one is to come back, or None. A question gives none."""
    text = text or ""
    if BACK.search(text):
        return ""
    m = ASK.search(text)
    if not m or re.match(r"[^.!\n]*\?", text[m.end():]) or re.search(r"\b(?:если|если бы|if)\b[^.!?]*$", text[:m.start()], re.I):
        return None
    name = m["quoted"] or m["bare"]
    if not m["quoted"]:
        first, _, second = name.partition(" ")
        if first.casefold() in NONE:
            return None
        name = name if second[:1].isupper() and first[:1].isupper() else first
        if m["to"]:  # «переименую тебя в Тучку»: whom, and the name is who
            name = re.sub(r"у$", "а", re.sub(r"ю$", "я", name)) if len(name) > 3 else name
    name = tidy(name)
    return name if valid(name) else None


def cases(name, he):
    """The five forms of a Russian name: who, of, to, whom, by. A guess: the host sees it before it holds."""
    n, last, before = name[:-1], name[-1:].lower(), name[-2:-1].lower()
    if last == "а":
        return [name, n + ("и" if before in "гкхжшчщ" else "ы"), n + "е", n + "у", n + ("ей" if before in "жшчщц" else "ой")]
    if last == "я":
        return [name, n + "и", n + ("и" if before == "и" else "е"), n + "ю", n + "ей"]
    if re.search("[чшц]ко$|[шн]ышко$|[рл]ышко$", name):  # Облачко, Солнышко; but Коко and Марко stay as they are
        return [name, n + "а", n + "у", name, name + "м"]
    if last == "ь" and not he:
        return [name, n + "и", n + "и", name, name + "ю"]
    if last and last in "ьй":
        return [name, n + "я", n + "ю", n + "я", n + "ем"]
    if he and len(name) > 3 and re.search("[её]к$|ок$", name):  # Уголёк, Уголька; Дружок, Дружка
        stem = name[:-2] + ("ьк" if name[-3] == "л" else "йк" if name[-3] in "аоуеи" else "к")
        return [name, stem + "а", stem + "у", stem + "а", stem + "ом"]
    if last and last in "бвгджзклмнпрстфхцчшщ" and he:
        return [name, name + "а", name + "у", name + "а", name + ("ем" if last in "жшчщц" else "ом")]
    return [name] * 5


def latin(name):
    """The name in Latin letters: for the tag above the head and for the English self."""
    out = "".join(LETTERS.get(c, c).replace("-", "") if c in LETTERS else c for c in name.lower())
    return tidy(re.sub(r"(?<=[ -])\w", lambda m: m[0].upper(), out)) if out != name.lower() else name


def new(name, he, latin_="", forms=None, at="", was=()):
    """What stands in "renamed"."""
    return {"name": name, "latin": latin_ or latin(name), "cases": list(forms or cases(name, he)), "at": at, "was": [w for w in was if w != name]}


def typed(words, he):
    """What stands after /имя in the console: a name, a name and its Latin letters, or the five forms with commas. Returns what new() makes, or None."""
    forms = [tidy(x) for x in words.split(",")]
    if len(forms) == 5 and all(map(valid, forms)):
        return new(forms[0], he, forms=forms)
    name = tidy(words.strip(" «»\"'.!"))
    first, _, second = name.rpartition(" ")
    if first and valid(first) and not first.isascii() and re.fullmatch(r"[A-Za-z][A-Za-z0-9'-]*", second):
        return new(first, he, tidy(second))
    return new(name, he) if valid(name) else None


def lay(d, renamed):
    """(d as it is with the new name, the exchange for the texts of the soul). d: a character.json with what the other self says; english selves are known by their "tongue"."""
    if not renamed or not renamed.get("name"):
        return d, {}
    english = d.get("tongue") == "en"
    name, other = (renamed["latin"], renamed["name"]) if english else (renamed["name"], renamed["latin"])
    forms = renamed["cases"]
    old = [d["cases"]] * 5 if isinstance(d["cases"], str) else d["cases"]
    also = [a for a in d.get("also", ())]
    full = d.get("full_name")
    out = {**d}
    swap = {}
    if name != d["name"] and not renamed.get("first"):
        whole = renamed["latin"] + "AI" * (full or "").endswith("AI") if full else None
        for a, b in [*([(full, whole)] if full else []), (d["name"], name), *zip(old, [name] * 5 if english else forms), (d["latin"], renamed["latin"]), *((a, other if a.isascii() != name.isascii() else name) for a in also)]:
            swap.setdefault(a, b)
        out = through({k: v for k, v in d.items() if k not in ("callsign", "selves", "self_of", "tongue", "gender", "kinds")}, lambda s: exchange(s, swap))
        out = {**d, **out, "name": name, "latin": renamed["latin"], "cases": name if english else forms, "also": [swap[a] for a in also], **({"full_name": whole} if full else {})}
    if renamed.get("at"):  # whoever still says the old name means her, too
        out["also"] = [*dict.fromkeys([*out.get("also", ()), *(renamed.get("was") or ()), *(x for x in (d["name"], d["latin"]) if x != out["name"])])]
    return out, swap


def through(x, do):
    """do() with every text in x."""
    return {k: through(v, do) for k, v in x.items()} if isinstance(x, dict) else [through(v, do) for v in x] if isinstance(x, list) else do(x) if isinstance(x, str) else x


def exchange(text, swap):
    """The names in a text, all at once. What the old name means goes, for it is no longer true."""
    if not swap:
        return text
    for a, b in ((r" Зовут тебя так потому, что [^.\n]*\.", ""), (r" You are called so because [^.\n]*\.", ""), (r"(\(in Russian \w+), a \w+;", r"\1;")):
        text = re.sub(a, b, text)
    return re.sub(r"\b(?:" + "|".join(sorted(map(re.escape, swap), key=len, reverse=True)) + r")\b", lambda m: swap[m[0]], text)
