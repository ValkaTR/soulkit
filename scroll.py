"""Her answer in letters of one size, in a window that people can scroll. She scrolls it herself along with her voice, and leaves it alone once somebody else has.

She writes much faster than anybody reads, so the text does not run after what she writes but after what she says: the words she is saying stay near the middle.
Without a voice it goes at the pace of a reader. Nothing in the world drives the position, for a drag would hardly move it then: she sets it in small steps.
"""
import re, threading, time

STEP, REST, DONE = .025, .15, 3  # seconds between two steps while it moves, and between two looks while it does not; after how many quiet seconds she stops looking
MIDDLE = .45  # where in the window the words stand that she is saying
PACE = 15  # letters a second, for a reader
FASTEST, PULL = 260, 2.5  # units of the canvas a second; how eagerly it follows
CALM = 5  # seconds after somebody has scrolled
ROW = 33  # letters in a row, about


def rows(text):
    """How many rows it takes, about."""
    return sum(max(1, -(-len(line) // ROW)) for line in text.split("\n"))


def part(text, at):
    """How far down the letter stands in the text, 0 to 1."""
    line = text.rfind("\n", 0, at) + 1
    end = text.find("\n", at)
    whole = max(1, -(-len(text[line:end if end >= 0 else None]) // ROW))
    above = rows(text[:line - 1]) if line else 0
    return min(1, (above + min(whole, (at - line) / ROW + 1)) / rows(text))


def find(text, words, since=0):
    """Where she says these words: the first place after the last one, or else the first of all. (start, end) or None"""
    said = re.findall(r"\w+", words)[:6]
    if not said:
        return None
    look = re.compile(r"\W+".join(map(re.escape, said)))
    m = look.search(text, since) or look.search(text)
    return m and (m.start(), min(len(text), m.start() + len(words)))


class Scroll:
    def __init__(self, w, view, content, window, lock, voice=lambda: None):
        """view: the id of the ScrollRect; content, window: those of the RectTransforms of the text and of the frame around it.
        voice: () while she is silent, (words, how much of them is said, 0 to 1) while she speaks, None if she has no voice."""
        self.w, self.view, self.content, self.window, self.lock, self.voice = w, view, content, window, lock, voice
        self.text, self.fresh, self.since = "", False, 0
        self.lively = 0  # when something last happened
        self.reset()

    def reset(self):
        self.y, self.p, self.room, self.speed = 0, 0, 0, 0  # y: how far down it is; p: the same from 0 to 1, as it was last set; room: how far it can go
        self.at, self.start, self.touched = None, 0, 0  # at: the letter to be shown; start: where the sentence begins that she says; touched: when somebody else scrolled
        self.near = False  # whether what she says has been in the window since then

    def page(self, text, new, fresh):
        """What the window shows now. new: another page than before; fresh: her latest answer. Returns what is to be done to begin at the top."""
        self.text, self.lively = text, time.time()
        if not new:
            return []
        self.reset()
        self.fresh, self.since = fresh, time.time()
        return [self.put(0)]

    def put(self, p):
        return {"tool": "update_component", "args": {"id": self.view, "members": {"NormalizedPosition": {"x": 0, "y": p}}}}

    def goal(self):
        """The letter that people should see now, if any."""
        now = self.voice()
        if now is None:
            if self.fresh and not self.touched and (self.at or 0) < len(self.text):
                self.lively = time.time()
                self.at = min(len(self.text), int((time.time() - self.since) * PACE))
        elif now and (place := find(self.text, now[0], self.start)):
            if place[0] < self.start:  # she says it all once more
                self.touched = 0
            self.start, self.lively = place[0], time.time()
            self.at = round(place[0] + (place[1] - place[0]) * now[1])
        return self.at

    def look(self):
        """(where it stands, 0 to 1; the height of the text; the height of the window)"""
        r = self.w.call("run_batch", ops=[{"tool": "get_component", "args": {"id": self.view}},
                                          *({"tool": "reflect_get", "args": {"target": i, "path": "LocalComputeRect"}} for i in (self.content, self.window))])["results"]
        return r[0]["result"]["members"]["NormalizedPosition"]["value"]["y"], *(x["result"]["value"]["size"]["y"] for x in r[1:])

    def step(self, dt):
        """One step. Returns the seconds until the next one."""
        with self.lock:
            self.goal()
            if time.time() - self.lively > DONE and not self.speed:
                return REST
            p, tall, window = self.look()
            room = max(0, tall - window)
            if abs(p - self.p) > 1e-5:  # somebody else has scrolled
                self.touched, self.speed, self.y, self.p = time.time(), 0, p * self.room, p
                self.near = False
            grown, self.room = abs(room - self.room) > .5, room
            if not room:
                return REST
            line = part(self.text, self.at or 0) * tall
            self.near = self.near or self.y < line < self.y + window
            if self.touched and self.near and time.time() - self.touched > CALM and self.voice():
                self.touched = 0  # what she says is where they are looking: on together
            if not self.touched:
                off = min(max(line - MIDDLE * window, 0), room) - self.y
                if abs(off) < 1:
                    self.speed = 0
                else:
                    self.speed += (min(max(off * PULL, -FASTEST), FASTEST) - self.speed) * min(1, dt * 6)
                    self.y += self.speed * dt if abs(self.speed * dt) < abs(off) else off
            else:
                self.speed = 0
            self.y = min(max(self.y, 0), room)
            if self.speed or grown:  # a longer text would take the place where they read along
                self.p = self.y / room
                self.w.call("run_batch", ops=[self.put(self.p)])
            return STEP if self.speed else REST

    def run(self):
        last = time.time()
        while not getattr(self.w, "lost", False):
            try:
                now = time.time()
                rest = self.step(min(now - last, .1))
                last = now
            except Exception:  # the world is busy or closing; the text can still be scrolled by hand
                rest = 2
            time.sleep(rest)

    def begin(self):
        threading.Thread(target=self.run, daemon=True).start()
        return self
