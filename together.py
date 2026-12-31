"""A photo, and what somebody says to it: she gets both as one message. (What lies on her plate needs none of this: she looks there with every message, see plate.py.)

«Снять + голос» on the camera takes the picture and she begins to listen in the same moment. Either shutter pressed again then means «Готово».
A photo somebody takes while they are already speaking («Говорить», then «Снять») goes along in the same way; the panel shuts these buttons during a recording, so this is only for a press that comes in the same moment. One photo to one recording: a second one is sent by itself.
If nothing was said, or not understood, the photo goes without words."""
import threading, time

BUSY, DEAF = "без голоса: я слушала другого", "без голоса: сейчас не слышу"  # stands in the bubble when only the thing could be sent
TWICE = 1  # seconds: a second press so soon after the first is the same press


class Bundle:
    def __init__(self, who, quiet=False):
        self.quiet = quiet  # words alone get no reply
        self.who, self.open, self.thing, self.said = who, True, None, None  # open: they still speak
        self.done = False  # sent
        self.missed = None  # why there are no words
        self.by, self.at = None, 0  # where the thing came from, "camera", and when


class Together:
    def __init__(self, ears=lambda: None, send=lambda who, action, data: None):
        """ears(): the listen.Listener or None. send(who, action, data): a finished message, "show" or "said"."""
        self.ears, self.send, self.lock, self.now = ears, send, threading.RLock(), None  # now: what goes with the present recording
        self.last = None  # last: whose recording ended last, and what it was about

    def speaking(self, who):
        ears = self.ears()
        return bool(ears and not ears.closed and self.now and ears.same(self.now.who, who))

    def press(self, who, quiet=False):
        """«Говорить», or with quiet «Говорить без ответа». Whichever of the two ends the recording, the one that began it counts. A photo that comes along is always answered. Returns whether she begins to listen."""
        with self.lock:
            if not (ears := self.ears()):
                return False
            before, self.now = self.now, Bundle(who, quiet)
            if ears.press(who, quiet):
                return True
            self.now = before
            return False

    def same(self, a, b):
        ears = self.ears()
        return bool(ears and ears.same(a, b))

    def about(self):
        """What the present recording is about: "camera" or None."""
        now = self.now
        return now and now.by

    def done(self, who, by):
        """They press the button again from which their thing came, while they speak or just after: that only ends the recording. Returns whether it was that."""
        ears, now = self.ears(), self.now
        if self.speaking(who) and now and now.by == by:
            if time.time() - now.at > TWICE:
                ears.press(who)
            return True
        return bool(ears and ears.rests(who) and self.last and self.last[1] == by and self.same(self.last[0], who))

    def why(self):
        """Why she cannot listen now."""
        ears = self.ears()
        return DEAF if not ears or ears.closed else BUSY

    def add(self, who, action, data):
        """A photo that is ready. Returns whether it waits for the words; otherwise it is to be sent as always."""
        with self.lock:
            if not self.speaking(who) or self.now.thing:
                return False
            self.now.thing, self.now.by, self.now.at = (action, data), "camera", time.time()
            return True

    def heard(self, who, text, voice):
        with self.lock:
            if self.now:
                self.now.said = text, voice

    def over(self, who):
        """The recording has ended, with words or without."""
        with self.lock:
            b, self.now = self.now, None
            if b:
                b.open, self.last = False, (b.who, b.by)
                b.missed = getattr(self.ears(), "missed", None)
        if b:
            self.finish(b)

    def finish(self, b):
        with self.lock:
            if b.open or b.done:
                return
            thing, said, b.done = b.thing, b.said, True  # only once
        if thing:
            action, data = thing
            if said:
                typed = data.get("text") or ""
                data = {**data, "text": f"{typed} (и вслух:) {said[0]}" if typed else said[0], "voice": said[1]}
            elif b.missed:
                data = {**data, "mute": b.missed}
            self.send(b.who, action, data)
        elif said:
            self.send(b.who, "said", {"text": said[0], "voice": said[1], **({"quiet": True} if b.quiet else {})})
