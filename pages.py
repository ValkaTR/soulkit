"""Her last answers in the bubble, one to a page, each under the message it answers, with buttons to go back and forth and to close one.

Passing words ("Хм...", a hint, a reply to a boop) are shown too, but the next message takes their place, so that they never push an answer out.
Everybody in the world sees the same page and may turn it. So an answer that touches a secret stays only while its person is alone with her,
and a message that does is not shown at all while others are near.
"""
import datetime, threading, time

import character, scroll

ROOM = 400  # characters of a message to her; all of it is in logs/
LONGEST = 6000  # characters of an answer on one page; it is scrolled, see scroll.py
KEEP, READING = 10, 30  # pages; for how many seconds after turning back somebody counts as reading
NEW, OLD, OFF = (1, .95, .88), (.62, .66, .82), (.25, .28, .42)  # the latest page, an older one, an arrow that leads nowhere
EMBER = (1, .7, .35)
INK, FADED = (.02, .02, .02), (.42, .42, .45)  # her answer on white: the latest, an older one
ASKED, ASKED_OLD = (.6, .8, 1), (.42, .52, .72)  # what somebody wrote to her


def clock(at):
    """[07:06:15], and with the date if it was not today."""
    t = datetime.datetime.fromtimestamp(at)
    return f"[{t:%H:%M:%S}]" if t.date() == datetime.date.today() else f"[{t:%Y-%m-%d %H:%M:%S}]"


def colour(c):
    return {"baseColor": dict(zip("rgba", (*c, 1))), "profile": "sRGB"}


class Pages:
    def __init__(self, w, text, number, back, forth, close, asked=None, window=None, voice=lambda: None, spin=None):
        """The ids of the texts. window: those of the parts that scroll the answer, see scroll.py; voice: what she is saying now."""
        self.spin, self.spins = spin, False  # the slot of what moves while people wait, see spinner.py
        self.line = None  # the field of the words before it; without it they stand in the window like all others
        self.w, self.ids = w, (text, number, back, forth, close, *([asked] if asked else []))
        self.default = "..."  # shown when no message is left
        self.newest = None  # the page she wrote last: it may be closed while it still grows
        self.pages, self.at, self.turned, self.shown = [], 0, 0, None
        self.lock = threading.RLock()  # the buttons are heard by another thread than the one she speaks in
        self.on = self.day = None  # the page in the window; the day on which it was drawn
        self.scroll = scroll.Scroll(w, *window, self.lock, voice).begin() if window else None

    def add(self, text, passing=False, polite=False, asked="", since=None, how=""):
        """A new message. asked: what it answers, with the name. polite: do not take the page away from somebody who is reading an older one.
        since: these words are shown while people wait, see tick(). What comes after them remembers how long that was. how: what made her say it by herself."""
        with self.lock:
            reading = self.at < len(self.pages) - 1 and time.time() - self.turned < READING
            before = self.pages.pop() if self.pages and self.pages[-1]["passing"] else {}
            began = before.get("since")
            # at: when she began to answer; sent: when the message came, which is when the words while people wait were shown first
            self.newest = {"text": text, "passing": passing, "asked": asked, "how": how, "at": time.time(), "sent": before["sent"] if asked and before.get("asked") == asked else time.time(), **({"since": began or since} if since else {"took": int(time.time() - began)} if began else {})}
            self.pages.append(self.newest)
            if len(self.pages) > KEEP:
                self.pages.pop(0)
                self.at = max(self.at - 1, 0)
            if not (polite and reading):
                self.at = len(self.pages) - 1
            self.at = min(self.at, len(self.pages) - 1)
            self.show()

    def more(self, text):
        """The latest message has grown."""
        with self.lock:
            self.newest["text"] = text
            if self.shown and self.pages:
                self.show()

    def tick(self, page, words):
        """The seconds go on under the words that are shown while people wait. Returns False once something else has come."""
        with self.lock:
            if self.newest is not page or not page.get("since") or not any(p is page for p in self.pages):
                return False
            page["text"] = f"{words} {int(time.time() - page['since'])} сек."
            self.show()
            return True

    def replace(self, text):
        """Take the latest message away at once and show passing words instead."""
        with self.lock:
            self.pages = [p for p in self.pages if p is not self.newest]
            self.at = min(self.at, max(len(self.pages) - 1, 0))
            self.add(text, True)

    def about(self, talk, who, alone):
        """The latest message is her answer in this exchange (one of Soul.talk, which may become private later)."""
        with self.lock:
            self.newest.update(talk=talk, who=who, passing=talk["private"] and not alone)
            if self.newest["passing"] and self.newest["asked"]:  # her answer is discreet, the message may not be
                self.newest["asked"] = ""
                if self.pages:
                    self.show()

    def guard(self, alone):
        """Take out what others must not find here. alone: tells whether a person is alone with her."""
        with self.lock:
            if self.shown and self.pages and self.day != datetime.date.today():  # what was said before midnight gets its date
                self.show()
            private = [p for p in self.pages if not p["passing"] and p.get("talk", {}).get("private")]
            gone = [p for p in private if not alone(p["who"])]
            if gone:
                now = self.pages[self.at]
                self.pages = [p for p in self.pages if not any(p is g for g in gone)] or [self.empty()]
                self.at = next((i for i, p in enumerate(self.pages) if p is now), len(self.pages) - 1)
                self.show()

    def current(self):
        """The page that is shown, if there is one."""
        with self.lock:
            return self.pages[self.at] if self.pages else None

    def turn(self, step):
        with self.lock:
            if not self.pages:
                return
            self.at, self.turned = min(max(self.at + step, 0), len(self.pages) - 1), time.time()
            self.show()

    def empty(self):
        return {"text": self.default, "passing": True}

    def again(self, default):
        """Her language has changed. The messages stay as they were said, only the greeting is a new one."""
        with self.lock:
            for p in self.pages:
                if p["text"] == self.default:
                    p["text"] = default
            self.default, self.shown = default, None
            if self.pages:
                self.show()

    def last_one(self):
        """Whether only the default message is left, which cannot be closed."""
        return len(self.pages) == 1 and self.pages[0]["text"] == self.default

    def close(self):
        """Take away the page that is shown. The next newer one takes its place, or else the one before it."""
        with self.lock:
            if not self.pages or self.last_one():
                return
            del self.pages[self.at]
            self.pages = self.pages or [self.empty()]
            self.at = min(self.at, len(self.pages) - 1)
            self.show()

    def clear(self):
        with self.lock:
            self.pages, self.at = [], 0

    def show(self):
        n, last, self.day = len(self.pages), self.at == len(self.pages) - 1, datetime.date.today()
        page = self.pages[self.at]
        text = self.pages[self.at]["text"].strip().replace("<", "‹").replace(">", "›")[:LONGEST] or "..."  # Resonite reads <...> as formatting
        if "at" in page and (not page["passing"] or page.get("talk")):  # her answers have a time, hints and «Думаю...» have none
            text = f"{clock(page['at'])} {character.me.tag}: " + (f"({page['how']}) " if page.get("how") else "") + text
        asked = " ".join(self.pages[self.at].get("asked", "").split()).replace("<", "‹").replace(">", "›")
        if asked:
            asked = f"{clock(page['sent'])} {asked if len(asked) <= ROOM else asked[:ROOM].rstrip() + '...'}"
        look = ((text, INK if last else FADED), (f"{self.at + 1}/{n}" + (" · последнее" if last else "") + (f" · {took} сек." if (took := self.pages[self.at].get("took")) else ""), EMBER if last else OLD),
                ("◀", NEW if self.at else OFF), ("▶", OFF if last else NEW), ("✕", OFF if self.last_one() else NEW),
                (asked, ASKED if last else ASKED_OLD))
        turns = bool(self.spin and page["passing"] and page.get("since"))
        waits = text + " " if turns and self.line else None
        if waits:
            look = (("", look[0][1]), *look[1:])
        old = self.shown or (None,) * 6
        ops = [{"tool": "update_component", "args": {"id": i, "members": {"Content": t, "Color": colour(c)}}} for i, (t, c), was in zip(self.ids, look, old) if (t, c) != was]
        if waits:
            ops.append({"tool": "update_component", "args": {"id": self.line, "members": {"Value": waits}}})
        if self.spin and turns != self.spins:
            ops.append({"tool": "update_slot", "args": {"id": self.spin, "active": turns}})
            self.spins = turns
        if self.scroll:
            ops += self.scroll.page(text, page is not self.on, not page["passing"] and not page.get("seen"))
            self.on, page["seen"] = page, True
        if ops:
            self.w.call("run_batch", ops=ops)
            self.shown = look
