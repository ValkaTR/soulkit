"""The line at the bottom of the console where people type to her: the keys as a terminal sends them, editing, and what was typed before. It draws nothing itself, see console.py.

What was typed is remembered only while the program runs: it may be private, so it is not written to a file here."""
import re

LONGEST, REMEMBERED = 4000, 200  # letters in one message; messages to go back to
KEYS = {"\x1b[A": "before", "\x1bOA": "before", "\x1b[B": "after", "\x1bOB": "after", "\x1b[C": "right", "\x1bOC": "right", "\x1b[D": "left", "\x1bOD": "left",
        "\x1b[H": "home", "\x1bOH": "home", "\x1b[1~": "home", "\x1b[7~": "home", "\x01": "home", "\x1b[F": "end", "\x1bOF": "end", "\x1b[4~": "end", "\x1b[8~": "end", "\x05": "end",
        "\x1b[1;5D": "word left", "\x1b[1;3D": "word left", "\x1bb": "word left", "\x1b[1;5C": "word right", "\x1b[1;3C": "word right", "\x1bf": "word right",
        "\x7f": "rub", "\x08": "rub", "\x1b[3~": "delete", "\x04": "delete", "\x17": "rub word", "\x1b\x7f": "rub word", "\x1b\x08": "rub word", "\x1b[3;5~": "delete word", "\x1bd": "delete word",
        "\x15": "rub all", "\x0b": "delete all", "\x19": "back again", "\r": "send", "\n": "send", "\x1b\r": "new line", "\x1b\n": "new line",
        "\x1b[5~": "page up", "\x1b[6~": "page down", "\x1b[1;5H": "oldest", "\x1b[1;5F": "newest", "\x0c": "redraw",
        "\x1bOQ": "talk", "\x1b[12~": "talk", "\x1b[[B": "talk", "\t": "talk", "\x1b[2~": "insert", "\x1a": "undo", "\x1bOS": "notes", "\x1b[14~": "notes", "\x1b[[D": "notes", "\x1bOR": "door", "\x1b[13~": "door", "\x1b[[C": "door"}
PAD = {f"\x1bO{chr(112 + n)}": str(n) for n in range(10)} | {"\x1bOk": "+", "\x1bOm": "-", "\x1bOl": ",", "\x1bOn": "."}  # the number pad, as some terminals send it
NAMES = set(KEYS.values())
PIECE = re.compile(r"\x1b\[200~(?P<paste>.*?)\x1b\[201~|\x1b\[\[[A-E]|\x1b\[(?!\[)[0-?]*[ -/]*[@-~]|\x1bO.|\x1b[^\[O]|[^\x1b]", re.S)
ELSEWHERE = {"talk", "door", "page up", "page down", "oldest", "newest", "redraw", "notes", "escape"}  # for whoever draws it


class Pasted(str):
    """Never the name of a key, whatever stands in it."""


class Line:
    def __init__(self):
        self.text, self.at, self.cut = "", 0, ""  # at: where the cursor stands; cut: what Ctrl+W, U or K took away, for Ctrl+Y
        self.old, self.place, self.draft = [], None, ""  # place: which of the old messages is shown; draft: what was being typed before going back
        self.rest = b""  # half a letter, or half a key

    def feed(self, data, over=False):
        """What the keyboard sent. Returns what is to be done: ("send", words) or (the name of a key,)."""
        out = []
        for key in self.split(data, over):
            if isinstance(key, Pasted):
                self.put(key)
            elif key in ELSEWHERE:
                out.append((key,))
            elif key == "send":
                words = self.send()
                out.append(("send", words) if words else ("newest",))
            elif key in NAMES:
                self.press(key)
            else:
                self.put(key)
        return out

    def split(self, data, over=False):
        """The names of the keys, and letters or whole pasted pieces as they are. over: nothing more follows, so an Escape was only an Escape."""
        self.rest += data
        raw, self.rest = self.rest, b""
        for back in range(1, min(4, len(raw) + 1)):  # a letter whose second half is still on its way
            if raw[-back] >= 0xC0:
                if back < (2 if raw[-back] < 0xE0 else 3 if raw[-back] < 0xF0 else 4) and not over:
                    raw, self.rest = raw[:-back], raw[-back:]
                break
            if raw[-back] < 0x80:
                break
        text, i, out = raw.decode(errors="ignore"), 0, []
        while i < len(text):
            m = PIECE.match(text, i)
            pasting = text.startswith("\x1b[200~", i)
            if not m or pasting and m["paste"] is None:  # the rest of it has not come yet
                if not over or pasting:
                    self.rest = text[i:].encode() + self.rest
                    break
                i += 1
                out.append("escape")
                continue
            i = m.end()
            if m["paste"] is not None:
                out.append(Pasted(m["paste"]))
            elif key := KEYS.get(m[0]):
                out.append(key)
            elif (c := PAD.get(m[0], m[0])).isprintable():
                out.append(c)
        return out

    def put(self, text):
        text = re.sub(r"\x1b(?:\[[0-?]*[ -/]*[@-~])?|[\x00-\x09\x0b-\x1f\x7f-\x9f]", "", text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    "))[:LONGEST - len(self.text)]
        self.text, self.at = self.text[:self.at] + text + self.text[self.at:], self.at + len(text)

    def send(self):
        words, self.text, self.at, self.place, self.draft = self.text.strip(), "", 0, None, ""
        if words and self.old[-1:] != [words]:
            self.old = [*self.old, words][-REMEMBERED:]
        return words

    def word(self, way):
        """Where the word before or after the cursor begins or ends."""
        if way < 0:
            return len(re.sub(r"\w*\W*$" if not re.search(r"\w$", self.text[:self.at]) else r"\w+$", "", self.text[:self.at]))
        return self.at + re.match(r"\W*\w*", self.text[self.at:]).end()

    def press(self, key):
        t, at = self.text, self.at
        match key:
            case "left": self.at = max(0, at - 1)
            case "right": self.at = min(len(t), at + 1)
            case "home": self.at = 0
            case "end": self.at = len(t)
            case "word left": self.at = self.word(-1)
            case "word right": self.at = self.word(1)
            case "rub": self.text, self.at = t[:max(0, at - 1)] + t[at:], max(0, at - 1)
            case "delete": self.text = t[:at] + t[at + 1:]
            case "rub word": self.take(self.word(-1), at)
            case "delete word": self.take(at, self.word(1))
            case "rub all": self.take(0, at)
            case "delete all": self.take(at, len(t))
            case "back again": self.put(self.cut)
            case "new line": self.put("\n")
            case "before" | "after": self.go(-1 if key == "before" else 1)

    def take(self, a, b):
        if a < b:
            self.cut, self.text, self.at = self.text[a:b], self.text[:a] + self.text[b:], a

    def go(self, step):
        """To an older or a newer message; after the newest comes back what was being typed."""
        place = (len(self.old) if self.place is None else self.place) + step
        if not 0 <= place <= len(self.old) or self.place is None and step > 0:
            return
        if self.place is None:
            self.draft = self.text
        self.place = place if place < len(self.old) else None
        self.text = self.draft if self.place is None else self.old[place]
        self.at = len(self.text)
