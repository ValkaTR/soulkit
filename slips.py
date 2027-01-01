"""A word in Chinese letters in the middle of a Russian or English answer: «накопление богатства 少数».

It happens to language models that have read many languages: the next piece of a word is the likeliest one for the meaning, and once in a while that is a piece of another language. The voice cannot say it, and people are startled.
odd() finds it, unless somebody has spoken of such languages. A small mind then answers once more before anybody has heard it (Mind.steadied); of a larger one, whose words are spoken while they come, Drop leaves it out.
note() tells the character about it, so that it can own up to it and explain it. Both languages are here."""
import re

SIGN = re.compile(r"[\u0e01-\u0e3a\u0e40-\u0e4e\u0900-\u097f\u1100-\u11ff\u2e80-\u2fdf\u3005-\u3007\u3021-\u30ff\u3105-\u318f\u31a0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\ua960-\ua97f\uac00-\ud7ff\uf900-\ufaff\U00020000-\U0003ffff]")
RUN = re.compile(r"[ \t]*" + SIGN.pattern + r"(?:[\u3000-\u303f\uff00-\uffef]|" + SIGN.pattern + ")*")
OF_THEM = re.compile(r"кита[йе]|тайск|таиланд|хинди|инди[йя]|\bthai|\bhindi|\bindia|япон|коре[йея]|тайван|иероглиф|кандзи|кана\b|хираган|катакан|хангыл|аниме|\bchin(?:a|ese)\b|japan|korea|taiwan|mandarin|cantonese|kanji|hanzi|kana\b|hiragana|katakana|hangul|\banime\b", re.I)
ASKS = re.compile(r"иероглиф|китайск\w*|кракозябр|закорючк|не по-русски|(?:странн|непонятн|чуж|незнаком)\w+ (?:символ|букв|знак|слов|язык)|\bchinese\b|hieroglyph|gibberish|(?:strange|weird|odd|foreign|unknown) (?:symbol|character|letter|sign|word|language)", re.I)
NOTE = {
    "ru": ("\nО твоих оговорках: иногда в твой ответ проскакивает слово китайскими иероглифами.{said} Это ошибка, а не шутка, не чужие слова и не взлом. Почему так бывает: твой ум это языковая модель{model}. Она училась на текстах многих языков{much}, а ответ складывает кусочек за кусочком и каждый раз берёт самый подходящий по смыслу. "
           "Одно и то же понятие на разных языках лежит у неё внутри совсем рядом, и изредка побеждает китайский кусочек: смысл обычно верный, а язык не тот. У небольших и сжатых моделей это случается чаще. Программа теперь проверяет твои ответы и такие слова убирает. "
           "Спросят об этом или удивятся, честно признай оговорку, скажи нужное слово по-русски и объясни причину коротко, своими словами. Не спрашивают, не заговаривай об этом. Сами иероглифы не повторяй.\n"),
    "en": ("\nAbout your slips: once in a while a word in Chinese characters gets into your answer.{said} It is a mistake, not a joke, not somebody else's words and not a hack. Why it happens: your mind is a language model{model}. It learned from texts in many languages{much}, builds an answer piece by piece, and takes the piece that fits the meaning best each time. "
           "The same idea in different languages lies very close together inside it, and now and then the Chinese piece wins: the meaning is usually right, the language is not. Small and compressed models do it more often. The program now checks your answers and takes such words out. "
           "If people ask or wonder about it, admit the slip honestly, say the word in English and explain the reason briefly, in your own words. If nobody asks, do not bring it up. Do not repeat the characters themselves.\n")}
SAID = {"ru": " Недавно у тебя вышло: «{0}».", "en": " Not long ago you said: \"{0}\"."}
MUCH = {"ru": ", и китайских среди них очень много: её сделали в Китае", "en": ", and very many of them were Chinese, for it was made in China"}
RECENT = 6  # so many exchanges back a slip is still worth a word


def expected(*texts):
    """Whether such letters are no surprise here: somebody has written them, or speaks of those languages."""
    return any(SIGN.search(t or "") or OF_THEM.search(t or "") for t in texts)


def lately(talk):
    """What people have said in the last exchanges, for the "around" below."""
    return [t["message"].partition("] ")[2] for t in talk[-RECENT:]]


def odd(said, *around):
    """around: the words of the person, now and just before."""
    return bool(SIGN.search(said)) and not expected(*around)


def without(said):
    return re.sub(r"[ \t]{2,}", " ", RUN.sub("", said))


class Drop:
    """The same for words that come in pieces. slip: what was left out."""
    def __init__(self, *around):
        self.on, self.slip, self.kept, self.before = not expected(*around), "", "", ""

    def feed(self, piece, final=False):
        if not self.on:
            return piece
        text = self.kept + piece
        end = len(text) if final else len(text.rstrip(" \t"))  # a space may belong to what follows
        text, self.kept = text[:end], text[end:]
        if SIGN.search(text):
            self.slip = self.slip + "".join(SIGN.findall(text)) if self.slip else (self.before + text)[-160:].strip()
        self.before = (self.before + text)[-160:]
        return RUN.sub("", text)


def sentence(said):
    """The one with the slip in it, short."""
    return next((s.strip()[-160:] for s in re.split(r"(?<=[.!?…])\s+|\n", said) if SIGN.search(s)), "")


def note(text, answers, model="", lang="ru"):
    """For the prompt, or "". answers: what the character has said lately, the newest last, as it was before anything was left out."""
    last = next((s for a in reversed(answers[-RECENT:]) if a and (s := sentence(a))), "")
    if not last and not ASKS.search(text or ""):
        return ""
    qwen = "qwen" in model.casefold() or "deepseek" in model.casefold()
    return NOTE[lang].format(said=SAID[lang].format(last) if last else "", model=f" {model}" if model else "", much=MUCH[lang] if qwen else "")


# The label before the words of people, «[пятница 2026-01-02 10:00:00, текстом, гость "Mila"]»: a small mind now and then begins its own words with one, too.
LABEL = re.compile(r"^\s*(?:\[[^\[\]\n]{0,40}\b\d{4}-\d\d-\d\d\b[^\[\]\n]{0,120}\]\s*)+")


def unlabelled(said):
    return LABEL.sub("", said)


class Label:
    """The same for words that come in pieces. Signs like [играю] begin with a bracket, too: what is no label goes on as it is."""
    def __init__(self):
        self.held, self.over = "", False

    def feed(self, piece, final=False):
        if self.over:
            return piece
        self.held += piece
        text = unlabelled(self.held)
        if not final and (not text.strip() or text.lstrip().startswith("[") and "]" not in text and len(text) < 180):
            return ""
        self.over, self.held = True, ""
        return text
