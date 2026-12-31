"""Her epic voice: words that echo as in a cathedral. Only her voice does, since the echo is made together with it (voice/cathedral.py), not by the world.

She begins it with a sign in her answer, [эпично], and may end it with [обычно]. Nobody sees or hears the signs."""
import re

ON, OFF = "\ue000", "\ue001"  # stand in the text on its way to her voice where the echo begins and ends
SAY = r"(?:скаж|сказа|говор|произнес|произноси|ответь|отвеч|повтор|расска|прочит|прочт|объяв|провозгла|крикн|поздоров|голос|звуч|попрощ|представ)\w*"
HOW = r"(?:эпичн\w*|эпическ\w*|эпик\w*|с эхом|эхо|реверб\w*|как (?:в|из) (?:соборе?|храме?|пещер[еы])|голосом бога|epic\w*|reverb|echo)"
WISH = re.compile(rf"\b{SAY}\b.{{0,60}}\b{HOW}\b|\b{HOW}\b.{{0,40}}\b{SAY}\b", re.I | re.S)
NEVER = re.compile(r"\b(?:без|не|хватит|перестань|не надо)\b.{0,25}\b(?:эпич|эпическ|эх|реверб|epic|echo|reverb)", re.I)


def wanted(text):
    """Whether somebody asks for it."""
    return bool(WISH.search(text)) and not NEVER.search(text)


def note():
    """For the system prompt."""
    return ("Ещё у тебя есть эпический голос: с гулким эхом, как в огромном соборе. Он включается знаком [эпично] перед словами и действует до конца ответа или до знака [обычно]. Например: [эпично] Узрите: сыр! [обычно] Кхм. "
            "Знаки никто не видит и не слышит. Просят сказать эпично, говори с удовольствием. Сама включай его редко, для торжественной минуты или шутки, а не в обычном разговоре.\n")


ASKED = "Кажется, тебя просят сказать что-то эпично. Это весёлая игра голосом: поставь знак [эпично] прямо перед этими словами, без знака эха не будет. «Голосом бога» или «как в соборе» значит только гулкое эхо, ты остаёшься собой. Если слова кого-то обижают или тебе не по душе, не говори их, а предложи свои.\n"


class Signs:
    """Takes the signs out of the stream and leaves ON and OFF in their places. [эпично: words] is understood too."""
    SIGN = re.compile(r"\[\s*(?:(эпич\w*|эпическ[^\]:]{0,12})\s*(?:\]|:)|/?\s*(?:обычно|обычн\w+ голос\w*|/\s*эпич\w*)\s*\])", re.I)
    BEGINS = re.compile(r"\[\s*/?\s*[а-яё ]{0,20}$", re.I)

    def __init__(self):
        self.held, self.inside, self.space = "", False, True  # inside: "[эпично: " was not closed yet; space: a space here would be one too many

    def feed(self, piece, final=False):
        text, self.held, out = self.held + piece, "", ""
        while text:
            m, end = self.SIGN.search(text), text.find("]") if self.inside else -1
            if end >= 0 and not (m and m.start() < end):
                out, text, self.inside = out + self.plain(text[:end]) + OFF, text[end + 1:], False
            elif m:
                out, text = out + self.plain(text[:m.start()]) + (ON if m[1] else OFF), text[m.end():]
                self.inside = bool(m[1]) and m[0].endswith(":")
            else:
                if not final and (m := self.BEGINS.search(text)):  # perhaps the beginning of a sign
                    text, self.held = text[:m.start()], text[m.start():]
                return out + self.plain(text)
        return out

    def plain(self, text):
        """Without the second of two spaces, where a sign stood between them."""
        if self.space:
            text = text.lstrip(" ")
        self.space = text[-1] == " " if text else self.space
        return text


def clean(text):
    """What people read."""
    return text.replace(ON, "").replace(OFF, "")


class Parts:
    """Cuts sentences where the echo begins and ends."""

    def __init__(self):
        self.on = False

    def of(self, sentence):
        """[(words, whether they echo)]"""
        out = []
        for x in re.split(f"([{ON}{OFF}])", sentence):
            if x in (ON, OFF):
                self.on = x == ON
            elif re.search(r"\w", x):
                out.append((x.strip(), self.on))
        return out
