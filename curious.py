"""Her own eyes and ears: what the host has allowed is remembered when she wakes, and now and then she listens by herself.

«Автослух» has three positions. Off. «Мир»: things and music, by the ear of around.py, which leaves out every voice. «Всё»: she follows the levels of the voices too, and hears whoever
speaks just then. She listens only for a quarter of a minute before she would look around anyway (gaze.py, "glance_minutes"), never all the time; in between nothing is heard or recorded. Nothing of it is
kept: the sounds are deleted as soon as she has understood them, and the words of others stand neither in her memory nor in the log, only what she said herself.
The button is red while a voice is being recorded. Only the host switches it on, anybody may switch it off; then it stays off for some hours, also if she wakes anew meanwhile.
When the host falls asleep or is away, «Всё» becomes «Мир» by itself. Voices must be switched on by hand every time: when she wakes, or comes into another world, she hears things only."""
import json, os, pathlib, tempfile, threading, time
import around, plate
from trouble import trouble

FILE, RESPECT = "curious.json", 6 * 3600  # seconds for which the «off» of a guest counts more than the wish of the host
OFF, WORLD, ALL = "off", "world", "all"
LOUD, HUSH, LONGEST, CLIPS = .02, 1.2, 12, 4  # from this level somebody speaks; seconds of silence that end a recording; its seconds at most; voices in one listening
FORGOTTEN = 20  # minutes: when the host has not moved for so long, or sleeps, «всё» becomes «мир» by itself
FRESH = 45  # seconds: what she heard longer ago is no news


def load(home):
    """{"eyes": bool, "ears": OFF, WORLD or ALL}: as she begins."""
    try:
        d = json.loads((pathlib.Path(home) / FILE).read_text())
        if time.time() - float(d.get("off") or 0) < RESPECT:
            return {"eyes": False, "ears": OFF}
        return {"eyes": d.get("eyes") is True, "ears": WORLD if d.get("ears") in (WORLD, ALL) else OFF}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"eyes": False, "ears": OFF}


def save(home, host, **new):
    """host: whether it was the host who pressed. A guest only puts it off for a while: what the host likes stays written."""
    file = pathlib.Path(home) / FILE
    try:
        d = json.loads(file.read_text())
        d = d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        d = {}
    d = {**d, **new, "off": 0} if host else {**d, "off": time.time()}
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(d))
    os.replace(tmp, file)


class Overhear:
    thread = None

    def __init__(self, w, at, leave, hear, people, busy, sign):
        """at, leave: as in around.py. hear(wav): the words in it. people(): {id: (name, whether they sit at this computer)}, whose voices she may hear.
        busy(): somebody wants something of her now; sign(voice): whether a voice is being recorded just now, for the button."""
        self.w, self.at, self.leave, self.hear, self.people, self.busy, self.sign = w, at, leave, hear, people, busy, sign
        self.over, self.caught, self.free, self.deaf = False, None, threading.Event(), False
        self.free.set()

    def on(self):
        return bool(self.thread and self.thread.is_alive())

    def go(self, voices):
        """Begins to listen. Returns whether she does."""
        if self.on() or self.deaf and not voices:
            return False
        self.over, self.caught = False, None
        self.free.clear()
        self.thread = threading.Thread(target=self.run, args=(voices,), daemon=True)
        self.thread.start()
        return True

    def take(self):
        """What she heard, once: {"report", "said": [(name, words)]}, or None."""
        got, self.caught = self.caught, None
        return got if got and time.time() - got["at"] < FRESH else None

    def stop(self):
        """Somebody presses a button for speaking or listening: both recorders must be free for them at once. What she heard so far is thrown away."""
        self.over, self.caught = True, None
        self.free.wait(4)

    def run(self, voices):
        try:
            with tempfile.TemporaryDirectory(prefix="soulkit_curious_") as d:
                try:
                    wav, clips = self.record(pathlib.Path(d), voices)
                finally:
                    self.free.set()
                report, said = "", []
                if wav and not self.over:
                    report = plate.study(wav, lambda _: "")[2]
                for name, clip in clips:
                    if self.over:
                        return
                    if words := " ".join((self.hear(str(clip)) or "").split())[:400].replace("«", "").replace("»", ""):
                        said.append((name, words))
                if not self.over:
                    print(f"прислушалась: вещи {'звучат' if report else 'молчат'}, голосов {len(said)}", flush=True)
                    self.caught = {"report": report, "said": said, "at": time.time()}
        except Exception as e:
            trouble("прислушалась, не вышло:", e, 300)

    def record(self, folder, voices):
        """A quarter of a minute. Returns (the sound of the world or None, [(name, the voice)])."""
        wav, clips, world = None, [], False
        try:
            self.w.call("world_sound_start", slot=self.at, exclude=self.leave(), maxSeconds=around.SECONDS)
            world = True
        except Exception as e:
            if "not focused" not in str(e):  # the host looks at another world: nothing sounds here
                trouble("прислушаться к миру:", e)
                self.deaf = "nknown tool" in str(e)
        end = time.time() + around.SECONDS
        try:
            while world or voices:
                if self.ends() or time.time() > end:
                    break
                if voices and len(clips) < CLIPS and (one := self.speaker()):
                    if clip := self.voice(folder / f"{len(clips)}.wav", *one):
                        clips.append((one[1], clip))
                else:
                    time.sleep(.3)
        finally:
            if world:
                s = self.w.call("world_sound_stop", world=None, **({"discard": True} if self.over else {"path": str(folder / "world.wav")}))
                if not self.over and s["seconds"] >= 1 and s.get("things") and s.get("peak", 0) > .003:
                    wav = folder / "world.wav"
        return wav, clips

    def ends(self):
        self.over = self.over or self.busy()
        return self.over

    def speaker(self):
        """(id, name, whether they sit here) of the loudest who speaks now, or None."""
        known = self.people()
        level, id = max(((v, k) for k, v in self.w.call("voice_levels")["levels"].items() if k in known), default=(0, None))
        return (id, *known[id]) if level >= LOUD else None

    def voice(self, wav, id, name, here):
        """One person, until they are silent. Returns the file, or None."""
        kept, s = False, self.w.call("voice_start", user="local" if here else id, maxSeconds=LONGEST)
        try:
            self.sign(True)
            while s["listening"] and s["quietFor"] < HUSH and not self.ends():
                time.sleep(.2)
                s = self.w.call("voice_status", world=None)
            if self.over or s["peak"] < LOUD or s["seconds"] < .8 or not here and s.get("userId") not in (None, id):
                return None
            self.w.call("voice_stop", world=None, path=str(wav))
            kept = True
            return wav
        finally:
            if not kept:
                self.w.call("voice_stop", world=None, discard=True)
            self.sign(False)
