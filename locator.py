"""Radio amateurs tell where they are with a Maidenhead locator: KO29JK is a small square in Tallinn. Her mind knows how it works but loses itself in the arithmetic, so the program works it out and she only retells it.
Nothing is asked on the internet, see geo.py."""
import math, re, time

import geo

ALIKE = str.maketrans("АВЕКМНОРСТХІаеорсхі", "ABEKMHOPCTXIaeopcxi")  # typed with the Russian layout they look the same
# a signal report is often written together with it: S58LKO28JK is report 58, L for "locator", KO28JK
WHOLE = re.compile(r"(?<![^\W_])([A-Z]?[1-5][1-9][1-9]?[A-Z]?)?([A-R]{2}\d\d[A-X]{2})(?:\d\d)?(?![^\W_])")
SHORT = re.compile(r"(?<![^\W_])([A-R]{2}\d\d)(?![^\W_])")
RADIO = re.compile(r"локатор|квадрат|позывн|радио|связ[ьи]\b|рапорт|мгц|\bкгц|\bqth\b|\bqso\b|\bcq\b|locator|maidenhead|grid|call ?sign|\bradio\b|\bham\b|\bmhz\b|\bkhz\b", re.I)
REPORT = re.compile(r"(?:рапорт\w*|report|\brst?\b)\W{0,3}([1-5][1-9][1-9]?)\b", re.I)
ASKS = re.compile(r"\bгде\b|откуда|стран|город|расстоян|дал[её]к|километр|\bкм\b|локатор|квадрат|направлени|азимут|\bwhere\b|country|\bcity\b|\btown\b|distance|\bfar\b|\bkm\b|kilomet|locator|\bgrid\b|direction|bearing", re.I)
KEEP, MOST = 30 * 60, 3  # seconds a locator stays in the talk; how many at once
SIDES = ("север", "северо-восток", "восток", "юго-восток", "юг", "юго-запад", "запад", "северо-запад")


def find(text):
    """([locators], signal report or None) of a message. Six signs in capitals are unmistakable enough; small letters or four signs count only in talk about radio."""
    text = text or ""
    radio = RADIO.search(text)
    text = text.translate(ALIKE)
    if radio:
        text = re.sub(r"[A-Za-z0-9]+", lambda m: m[0].upper(), text)
    found, report = [], None
    for m in WHOLE.finditer(text):
        found.append(m[2])
        if m[1]:
            report = report or re.search(r"\d+", m[1])[0]
    if radio:
        found += SHORT.findall(text)
    return list(dict.fromkeys(found)), report


def middle(loc):
    """(latitude, longitude) of the middle of its square."""
    a, b, c, d = ord(loc[0]) - 65, ord(loc[1]) - 65, int(loc[2]), int(loc[3])
    if len(loc) == 4:
        return b * 10 - 90 + d + .5, a * 20 - 180 + c * 2 + 1
    return b * 10 - 90 + d + (ord(loc[5]) - 64.5) / 24, a * 20 - 180 + c * 2 + (ord(loc[4]) - 64.5) / 12


def language():
    return "en" if "страна".isascii() else "ru"


def place(loc):
    a, b = middle(loc)
    where = f"{abs(a):.1f}° {'северной' if a >= 0 else 'южной'} широты, {abs(b):.1f}° {'восточной' if b >= 0 else 'западной'} долготы"
    t = geo.nearest(a, b)
    if not t:
        return f"{loc}: {where}; в 150 км вокруг нет ни одного города, скорее всего это море или безлюдные места"
    town = f"ближайший город {t['town']}" + (f", {t['km']} км от середины квадрата" if t["km"] >= 3 else "")
    if "city" in t:
        town += f", до большого города {t['city']} {t['city_km']} км"
    size = "" if len(loc) == 6 else "; квадрат из четырёх знаков большой, около ста километров, так что город может быть и другой"
    return f"{loc}: {geo.country(t['country'], language())}, {town}; {where}" + ("; рядом граница, страна может быть и соседняя" if t["border"] else "") + size


def between(one, two):
    (a, b), (c, d) = middle(one), middle(two)
    km = geo.apart(a, b, c, d)
    if km < 1:
        return ""
    p, q, w = math.radians(a), math.radians(c), math.radians(d - b)
    turn = math.degrees(math.atan2(math.sin(w) * math.cos(q), math.cos(p) * math.sin(q) - math.sin(p) * math.cos(q) * math.cos(w))) % 360
    return f"От {one} до {two} по прямой около {round(km)} км, направление: {SIDES[round(turn / 45) % 8]}"


def explained(report):
    out = f"Рапорт {report}: разборчивость {report[0]} из 5, сила сигнала {report[1]} из 9"
    return out + (f", тон {report[2]} из 9" if len(report) > 2 else "")


class Heard:
    """The locators of the talk, each person's own: «а в какой это стране?» comes a message later."""

    def __init__(self):
        self.of = {}

    def note(self, key, text, now=None):
        """For the answer to this message, "" if it is not about locators."""
        now = now or time.time()
        new, report = find(text)
        old = [(t, x) for t, x in self.of.get(key, []) if now - t < KEEP and x not in new]
        if new:
            self.of[key] = old = (old + [(now, x) for x in new])[-MOST:]
        elif not (old and ASKS.search(text or "")):
            return ""
        known = [x for _, x in old]
        lines = [place(x) for x in known] + [w for n, x in enumerate(known) for y in known[n + 1:] if (w := between(x, y))]
        report = report or (new and (m := REPORT.search(text)) and m[1])
        if report:
            lines.append(explained(report) + (". Буква L между рапортом и локатором значит «локатор»" if f"{report}L" in text.upper() else ""))
        return ("Программа уже точно расшифровала радиолюбительские локаторы (Maidenhead) из этого разговора: " + ". ".join(lines) +
                ". Сама не пересчитывай и не ищи, верь этому, перескажи своими словами только то, о чём спросили. Если это всё-таки не локатор, а что-то другое, не обращай внимания.\n")
