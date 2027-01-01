"""The button «Послушать мир»: for a quarter of a minute Soul hears what sounds around her: a thing somebody has brought, music, the weather. Never people.

The mod puts a virtual ear at her nose (world_sound_start and so on, McpLink). It hears clips and media players as loud as they are there, and leaves out every voice, every stream,
everything on somebody's avatar, and Soul herself. What somebody holds in a hand counts as a thing.
Then it goes the same way as a sound from the plate: sounds/analyse.py says what it may be and how it sounds, and her mind reads that. Where the sounds come from she is not told, only what her ears make of them.
Nothing is heard before the button is pressed; listening by herself is another button, see curious.py. The recordings stay in sounds/ of her folder while "keep_recordings" in config.json is true; «Забудь меня» deletes those of the person who pressed."""
import pathlib, tempfile, threading, time
import character, plate, recordings
from trouble import trouble

SECONDS = 15
PAUSE, TWICE, TAP = 1.5, .3, 1  # seconds, as in listen.py: rest after a recording; a second press so soon after the first is the same press; whoever ends it sooner than that has only touched the button
LISTEN, THINKS, CANNOT = "Послушать мир", "Думаю, что это...", "Послушать мир: пока не умею"
READY, OPEN, BUSY, DEAF = "2f7f86", "2e6fd6", "3a4690", "3b3f55"  # colours; never red, that is only for a microphone


class Around:
    swap = plate.Plate.swap
    first = None  # curious.py: what has to end before this ear can open
    thinks = dropped = False  # she works out what she has heard; somebody has held «Стоп» meanwhile

    def __init__(self, w, ids, at, leave, home, given, say, hear=lambda wav: ""):
        """ids: "msg", the message field, and the button's text and colour, "t" and "i". at: the slot where her ears are. leave(): the ids of the slots she does not hear, herself above all.
        given(who, {"name", "kind", "report", "file", "text", "around"}): what she heard; say(text): a hint for the bubble; hear(wav): the words in it, or ""."""
        self.w, self.ids, self.at, self.leave, self.home, self.given, self.say, self.hear = w, ids, at, leave, pathlib.Path(home), given, say, hear
        self.lock, self.who, self.since, self.over, self.done, self.closed, self.drawn = threading.Lock(), None, 0, 0, False, False, None
        try:
            w.call("world_sound_status", world=None)
            self.can = plate.HEARS.exists()
        except Exception as e:  # Resonite still runs with an older mod
            trouble("мир не слышу:", e)
            self.can = False
        self.idle()

    def draw(self, text, colour):
        """A failure here must not end a recording."""
        if (text, colour) == self.drawn or self.closed:
            return
        try:
            self.w.call("run_batch", ops=[{"tool": "update_component", "args": {"id": self.ids["t"], "members": {"Content": text}}}, {"tool": "update_component", "args": {"id": self.ids["i"], "members": {"Tint": plate.tint(colour)}}}])
            self.drawn = text, colour
        except Exception as e:
            trouble("кнопка «Послушать мир»:", e)

    def idle(self):
        self.draw(*((LISTEN, READY) if self.can else (CANNOT, DEAF)))

    def again(self):
        """Her language has changed."""
        self.drawn = None
        if not self.who:
            self.idle()

    def press(self, who, text=""):
        """text: what is written on the panel, it goes along. A press while she listens ends it sooner. Returns whether she begins to listen."""
        with self.lock:
            now = time.time()
            if self.closed or now - self.over < PAUSE:
                return False
            if self.who:
                self.done = self.done or now - self.since > TWICE
                return False
            if self.can:
                self.who, self.since, self.done = who, now, False
        if not self.can:
            self.say("Слушать мир я пока не умею: для этого нужен новый мод и перезапуск Resonite.")
            return False
        threading.Thread(target=self.listen, args=(who, text), daemon=True).start()
        return True

    def listen(self, who, text):
        got = taken = None
        try:
            with tempfile.TemporaryDirectory(prefix="soulkit_world_") as d:
                wav = pathlib.Path(d) / "world.wav"
                if self.first:
                    self.first()
                self.w.call("world_sound_start", slot=self.at, exclude=self.leave(), maxSeconds=SECONDS)
                if taken := text:  # at once, so that nobody sends it a second time
                    self.swap(text, "")
                heard = self.record(wav)
                if self.closed:
                    return
                if not heard:
                    if taken:
                        self.swap("", text)
                    return
                self.draw(THINKS, BUSY)
                self.dropped, self.thinks = False, True
                r, kind, told = plate.study(wav, self.hear)
                if self.dropped:
                    if taken and not self.closed:
                        self.swap("", text)
                    return
                got = {"name": "", "kind": kind, "report": told, "file": self.keep(wav, who, {"name": "", "around": True, "kind": kind, "report": told, "measured": r}), "text": text, "around": True, "measured": r}
        except Exception as e:
            trouble("мир, не вышло:", e, 400)
            if not self.closed:
                if taken:
                    self.swap("", text)
                self.say(f"Мир сейчас беззвучен для меня: {character.HOST} смотрит в другой." if "not focused" in str(e) else "Ой, прислушаться не получилось. Попробуй ещё раз.")
        finally:
            with self.lock:
                self.who, self.over, self.thinks = None, time.time(), False
            self.idle()
        if got and not self.closed:
            self.given(who, got)

    def drop(self):
        """«Стоп» was held while she works out what it was: she forgets it and says nothing."""
        self.dropped = self.thinks
        return self.dropped

    def record(self, wav):
        """Until the time is up or somebody presses again. Returns whether it counts."""
        try:
            while not (self.done or self.closed):
                s = self.w.call("world_sound_status", world=None)
                if not s["listening"]:
                    break
                self.draw(f"Слушаю мир, ещё {max(1, round(s['left']))} с", OPEN)
                time.sleep(.25)
        finally:  # whatever happened, her ears close
            s = self.w.call("world_sound_stop", world=None, **({"discard": True} if self.closed else {"path": str(wav)}))
        if self.done and s["seconds"] < TAP:
            return False
        if not self.closed and s["seconds"] < .5:  # that is no silence, she did not hear at all
            raise RuntimeError(f"nothing was recorded: {s}")
        print(f"мир: {s['seconds']} с, звучащих вещей {s.get('things')}, громкость до {s.get('peak')}", flush=True)
        return True

    def keep(self, wav, who, more):
        if not character.settings(self.home).get("keep_recordings", True):
            return None
        try:
            return recordings.Recordings(self.home, "sounds").add(wav, who.name, who.uid, who.host, more)
        except OSError as e:
            trouble("звук не сохранился:", e)

    def close(self):
        self.closed = True
