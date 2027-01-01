"""How a he speaks Russian. A mouse who is a he says «мыш», of himself and of any other; a she says «мышь», as the dictionary does.
And where a mind forgets that it is a he («Я рада вспомнить декабрь»), or a text of the program speaks to a she, the word gets the right ending.
Only Russian words are touched, so this module is the same for both selves of a character."""
import re

WORD = re.compile(r"[А-Яа-яЁё]+")
MOUSE = {"мышь": "мыш", "мышью": "мышом"}  # the other forms of «мыш» are those of any he: мыша, мышу, мыше; «мыши» serves both
SHE = re.compile(r"(?:[а-яё](?:ая|яя|ую|юю)|\b(?:эта|эту|та|ту|одна|одну|моя|мою|твоя|твою|наша|нашу|ваша|вашу|она|самка|сестра|девочка))[ -]+$", re.I)  # «маленькая мышь»: there it is a she
ME, YOU = (re.compile(rf"\b{who} +(?:(?:не|тоже|уже|так|очень|ещё|только|всегда|сегодня|там|здесь|бы|и|была|был|просто|часто|много)\s+){{0,3}}$", re.I) for who in ("я", "ты"))
ODD = {"шла": "шёл", "пошла": "пошёл", "пришла": "пришёл", "ушла": "ушёл", "нашла": "нашёл", "вышла": "вышел", "зашла": "зашёл", "подошла": "подошёл", "могла": "мог", "смогла": "смог", "помогла": "помог", "легла": "лёг", "берегла": "берёг",
       "принесла": "принёс", "несла": "нёс", "рада": "рад", "одна": "один", "сама": "сам", "готова": "готов", "должна": "должен", "согласна": "согласен", "спокойна": "спокоен", "свободна": "свободен", "уверена": "уверен", "счастлива": "счастлив", "растеряна": "растерян", "обижена": "обижен", "благодарна": "благодарен"}
NOUNS = {"скала", "сила", "смола", "мгла", "зола", "метла", "пчела", "юла", "стрела", "школа", "игла", "пила", "акула", "кукла"}  # «я скала»
TOLD = {"сама": "сам", "вызвала": "вызвал", "обещала": "обещал", "посчитала": "посчитал", "одна": "один"}  # in the texts of the program, where nobody else is meant
MICE = re.compile(r"\bмыш", re.I)
SPOKEN = ("said", "present", "glance", "muse", "roam", "diary", "month", "year")
LINE = "Ты самец, поэтому ты не «мышь», а «мыш»: «я мыш», «нет мыша», «вижу мыша», «с мышом». Так ты пишешь и говоришь всегда.\n"


def _like(new, old):
    return new.upper() if old.isupper() and len(old) > 1 else new[:1].upper() + new[1:] if old[0].isupper() else new


def _he(word):
    """The same word of a he, or None if it has no gender we know."""
    w = word.lower()
    if w in ODD:
        return _like(ODD[w], word)
    if len(w) > 3 and w.endswith(("ла", "лась")) and w not in NOUNS:
        return word[:-4] + _like("лся", word[-4:].lower()) if w.endswith("лась") else word[:-1]


def _mended(text, before, mouse, who):
    def one(m):
        w, near = m[0], (before + text[:m.start()])[-90:]
        if mouse and w.lower() in MOUSE and not SHE.search(near):
            return _like(MOUSE[w.lower()], w)
        if who and w[-1] in "аь" and who.search(near) and near.count("«") <= near.count("»"):  # in quotes somebody else may speak
            return _he(w) or w
        return w
    return WORD.sub(one, text)


def mouse(text):
    return _mended(text, "", True, None)


def mine(text, mouse=False):
    """What he has written of himself."""
    return _mended(text, "", mouse, ME)


def told(text):
    """What the program says to him."""
    text = re.sub(r"\b(?:" + "|".join(TOLD) + r")\b(?!\s+(?:программа|из|и та))", lambda m: _like(TOLD[m[0].lower()], m[0]), text, flags=re.I)
    return _mended(text, "", False, YOU)


class Words:
    """The same for words that come in pieces: the last one waits until it is whole."""

    def __init__(self, mouse, me=True):
        self.mouse, self.who, self.kept, self.before = mouse, ME if me else None, "", ""

    def feed(self, piece, final=False):
        text = self.kept + piece
        end = len(text) if final or not (m := re.search(r"[А-Яа-яЁё]+$", text)) else m.start()
        text, self.kept = text[:end], text[end:]
        out = _mended(text, self.before, self.mouse, self.who)
        self.before = (self.before + out)[-90:]
        return out
