"""Gives Soul a voice in the world: sentences go in, sound comes from her body. Without the voice model she simply stays silent."""
import json, pathlib, queue, re, select, subprocess, tempfile, threading, time

import character, smiley
from trouble import trouble

HERE = pathlib.Path(__file__).resolve().parent
LETTERS, WORK = 14, .65  # letters she says in a second, and seconds it takes to make one second of speech
PAUSES = 5, 30, 120, 600  # seconds before the voice program is started again after it broke once, twice and so on
PAUSED = 600  # the longest pause: after that she drops what she was saying, so that nobody waits for her for ever
RECENT = 100  # clips kept, so that she can say it again without making it anew
PLAYERS, AHEAD = 4, 2  # clips prepared in turn, AHEAD of them early, so that everybody's Resonite can fetch the next one during the current one; one more player, so that an echo may ring on


def sentences(text, final=False):
    """Split off the finished sentences. Returns (sentences, rest)."""
    parts = re.split(r"(?<=[.!?…])\s+|\n+", text)
    rest = "" if final else parts.pop()
    out = []
    for p in (x.strip() for x in parts):
        if out and len(out[-1]) < 12:  # "Ой!" sounds better together with what follows
            out[-1] += " " + p
        elif p:
            out.append(p)
    return out, rest


def split(text, room):
    """Cut a long sentence where people pause anyway, if making it whole would leave a gap. room: seconds until the speech so far ends. Returns (first part, rest)."""
    gap = len(text) / LETTERS * WORK - room
    if gap < 1:
        return text, ""
    cuts = [m.end() for m in re.finditer(r"\s[—–]\s|[;:,]\s", text) if m.end() >= 28 and len(text) - m.end() >= 20]
    return (text[:cuts[0]].strip(), text[cuts[0]:].strip()) if cuts else (text, "")


class Players:
    """Where her voice comes from: players on her body, which everybody's Resonite plays. avatar.Microphone does the same for a character who is a user himself."""

    def __init__(self, w, ids):
        self.w, self.ids = w, ids

    def bring(self, file):
        """A sound from the disk becomes a clip."""
        return self.w.call("import_file", world=None, path=file)["url"]

    def lay(self, i, clip):
        # A player that has come to the end still counts its time: with a longer clip in it, it would go on by itself, in the middle of what she is saying
        self.stop(i)
        self.w.set(self.ids[f"clip{i}"], URL=clip)

    def ready(self, i):
        return self.w.call("reflect_get", target=self.ids[f"clip{i}"], path="IsAssetAvailable")["value"]

    def tell(self, i, method):
        self.w.call("call_method", target=self.ids[f"player{i}"], method=method, args=[])

    def play(self, i):
        self.tell(i, "Play")

    def stop(self, i):
        self.tell(i, "Stop")

    def pause(self, i):
        self.tell(i, "Pause")

    def resume(self, i):
        self.tell(i, "Resume")

    def player(self, i):
        """What moves her lips."""
        return self.ids[f"player{i}"]

    def close(self):
        pass


class Take:
    """Sentences for a voice message: they go into files and are not said aloud."""

    def __init__(self, folder):
        self.folder, self.files, self.over = pathlib.Path(folder), [], threading.Event()


class Mouth:
    held = 0  # since when somebody holds her voice, 0: nobody does
    now = None  # what sounds: (its words, since when, for how long)

    def __init__(self, w, ids, moves=lambda on, player=None: None, who=None, room=lambda: True, out=None):
        """who: whose voice it is, a character. moves: told when she begins to speak, and with which player, and when she stops.
        room: whether the graphics card has room for the voice, asked before it is started again after a failure. out: where the sound goes, if not to the players on her body."""
        self.out, self.moves, self.room = out or Players(w, ids), moves, room
        self.todo, self.ready = queue.Queue(), queue.Queue()
        self.busy, self.turn = 0, 0  # busy: sentences not finished yet
        self.up = threading.Event()  # the voice has been ready once, or has failed
        self.dead, self.closed = False, False  # dead: without a voice for now, she answers in text; closed: for good
        self.hand = 0  # sentences taken from "todo" and not yet passed on
        self.talk = 0  # grows when she is hushed, and what belongs to an older one is not said
        self.words = {}  # player -> what its clip says
        self.rings = {}  # player -> when the echo of its last clip is over
        self.recent, self.cuts = {}, {}  # what she said lately: (words, epic) -> its clip; a long sentence -> the two parts it was said in
        self.lock, self.known, self.dir = threading.Lock(), {}, tempfile.TemporaryDirectory(prefix="soulkit_voice_")
        self.who, self.p, self.rest = who or character.me, None, threading.Event()
        (self.who.home / "logs").mkdir(mode=0o700, exist_ok=True)
        for work in (self.make, self.play):
            threading.Thread(target=work, daemon=True).start()

    def start(self, again):
        with (self.who.home / "logs/voice.log").open("a" if again else "w") as log:
            self.p = subprocess.Popen([HERE / "voice/.venv/bin/python", HERE / "voice" / ("fast.py" if character.settings(self.who.home).get("voice_engine") == "fast" else "server.py"), self.who.voice, self.who.voice_text, character.settings(self.who.home).get("voice_model") or ""], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=log, text=True, cwd=HERE / "voice", start_new_session=True)
        if self.closed:  # meanwhile
            self.p.kill()
        self.ask(300)  # wait until it is ready

    def stop(self):
        if self.p:
            self.p.terminate()
            try:
                self.p.wait(5)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait(5)

    def make(self):
        """Keeps the voice program running. If it breaks or hangs, she answers in text until it is back."""
        failed, again = 0, False
        while not self.closed:
            since = time.time()
            try:
                if again and not self.room():
                    raise RuntimeError("no room on the graphics card")
                self.start(again)
                self.dead, since = False, time.time()
                self.up.set()
                print("голос вернулся" if again else "голос готов", flush=True)
                self.work()
            except Exception as e:  # nothing that happens to her voice may silence her for good
                if self.closed:
                    return
                self.dead = True
                self.up.set()
                self.drop()
                failed = 1 if time.time() - since > 600 else failed + 1
                pause = PAUSES[min(failed, len(PAUSES)) - 1]
                print("голос пропал:", repr(e)[:300], f"(подробности в logs/voice.log). Попробую снова через {pause} с", flush=True)
                self.stop()
                again = True
                self.rest.wait(pause)

    def drop(self):
        """Forget what was still to be made: said much later it would only confuse people. It stands on her panel anyway."""
        n, self.hand = self.hand, 0
        while True:
            try:
                self.todo.get_nowait()
                n += 1
            except queue.Empty:
                break
        self.held = 0
        with self.lock:
            self.busy -= n

    def say(self, text, keep=False, epic=False, again=False):
        """Queue a sentence. keep: a fixed phrase, made once and reused; epic: with the echo of a cathedral; again: with the same sound as last time, if it is still there."""
        if (text := smiley.spoken(text)) and not self.dead:  # here, past which nothing goes: «:3» is not «three»
            with self.lock:
                self.busy += 1
            self.todo.put((self.talk, text.strip(), keep, epic, again))

    def record(self, those, folder, limit=90):
        """The sentences as WAV files in this folder, or [] if it did not work. Waits for it; what she says aloud meanwhile goes first."""
        take = Take(folder)
        those = [t for t in map(smiley.spoken, those) if t]
        for i, t in enumerate(those):
            if self.dead:
                break
            with self.lock:
                self.busy += 1
            self.todo.put((self.talk, t, take, False, i == len(those) - 1))
        end = time.time() + limit
        while not take.over.wait(.1) and time.time() < end and not self.dead:
            pass
        if take.over.is_set() and len(take.files) == len(those):
            return take.files
        for f in take.files:
            f.unlink(missing_ok=True)
        take.files = None  # whatever still comes is thrown away
        return []

    def hush(self):
        """Stop at once and drop everything that was still to be said."""
        self.talk += 1
        self.held = 0
        for i, until in list(self.rings.items()):  # the echo of what was already said
            if until > time.time():
                try:
                    self.out.stop(i)
                except Exception as e:
                    trouble("звук:", e)
        self.rings.clear()

    def spot(self):
        """(the words that sound now, how much of them is said, 0 to 1), or () if none do."""
        now = self.now
        return (now[0], min(1, max(0, ((self.held or time.time()) - now[1]) / max(now[2], .1)))) if now else ()

    def pause(self):
        """Hold her voice in the middle of a word, or let it go on from there. Returns whether it is held now, None if she says nothing."""
        if not self.busy or self.dead:
            self.held = 0
            return None
        self.held = 0 if self.held else time.time()
        return bool(self.held)

    def hold(self, talk, i=None):
        """Wait while her voice is held. i: the player that sounds now; echoes stop as well. Returns how long it took."""
        if not (since := self.held):
            return 0
        began, still = time.time(), [n for n, until in self.rings.items() if until > time.time() and n != i] + ([] if i is None else [i])
        for n in still:
            self.out.pause(n)
        self.moves(False)
        while self.held and talk == self.talk and not self.closed:
            if time.time() - since > PAUSED:
                self.hush()
            time.sleep(.03)
        took = time.time() - began
        if talk == self.talk and not self.closed:
            for n in still:
                if n in self.rings:
                    self.rings[n] += took if self.rings[n] else 0
                self.out.resume(n)
            if i is not None:
                self.moves(True, self.out.player(i))
        return took

    def done(self):
        with self.lock:
            self.busy -= 1

    def ask(self, limit=120):
        """The next answer of the voice program. limit: seconds after which it counts as hanging."""
        if not select.select([self.p.stdout], [], [], limit)[0]:
            raise RuntimeError("the voice program hangs")
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("the voice program ended")
        return json.loads(line)

    @staticmethod
    def remember(where, key, what):
        where.pop(key, None)
        where[key] = what
        while len(where) > RECENT:
            del where[next(iter(where))]

    def skip(self):
        self.hand -= 1
        self.done()

    def work(self):
        n, until, rest = 0, 0, None  # until: when all that is made so far will have been said
        while True:
            if rest:
                talk, text, keep, epic, again = rest
            else:
                try:
                    talk, text, keep, epic, again = self.todo.get(timeout=5)
                except queue.Empty:
                    if self.p.poll() is not None:  # better noticed now than at her next word
                        raise RuntimeError("the voice program ended")
                    continue
                self.hand += 1
            rest = None
            if isinstance(keep, Take):
                file = keep.folder / f"{time.time_ns()}.wav"
                if keep.files is not None:
                    self.p.stdin.write(json.dumps({"text": text, "out": str(file)}) + "\n")
                    self.p.stdin.flush()
                    if self.ask().get("out") and keep.files is not None:
                        keep.files.append(file)
                    else:
                        file.unlink(missing_ok=True)
                if again:  # the last one
                    keep.over.set()
                self.skip()
                continue
            if talk != self.talk:
                self.skip()
                continue
            clip = self.known.get((text, epic))
            if not clip and not keep:
                whole, (text, more) = text, again and self.cuts.get((text, epic)) or split(text, max(0, until - time.time()))
                if more:
                    self.remember(self.cuts, (whole, epic), (text, more))
                    with self.lock:
                        self.busy += 1
                    self.hand += 1
                    rest = (talk, more, keep, epic, again)
                clip = again and self.recent.get((text, epic))
            if not clip:
                n += 1
                pathlib.Path(self.dir.name).mkdir(mode=0o700, exist_ok=True)  # after some days the system tidies /tmp
                out = f"{self.dir.name}/{n}.ogg"
                self.p.stdin.write(json.dumps({"text": text, "out": out, **({"epic": True} if epic else {})}) + "\n")
                self.p.stdin.flush()
                r = self.ask()
                if not r.get("out"):
                    if r.get("error"):
                        print("не смогла сказать:", r["error"], flush=True)
                    self.skip()
                    continue
                try:
                    clip = (self.out.bring(out), r["seconds"], r.get("rings", 0))
                except Exception as e:  # the world's fault, not the voice's
                    trouble("не смогла сказать:", e)
                    self.skip()
                    continue
                finally:
                    pathlib.Path(out).unlink(missing_ok=True)
                if keep:
                    self.known[text, epic] = clip
                else:
                    self.remember(self.recent, (text, epic), clip)
            until = max(until, time.time()) + clip[1]
            i, self.turn = self.turn, (self.turn + 1) % PLAYERS
            while self.ready.qsize() >= AHEAD or talk == self.talk and time.time() < self.rings.get(i, 0):  # its player may still be sounding
                time.sleep(.05)
            try:
                self.out.lay(i, clip[0])  # now, so that everybody has it when its turn comes
            except Exception as e:
                trouble("не смогла сказать:", e)
                self.skip()
                continue
            self.hand -= 1
            self.words[i] = text
            self.ready.put((talk, i, *clip))

    def play(self):
        while not self.closed:
            job = None
            try:
                try:
                    job = self.ready.get(timeout=.7)
                except queue.Empty:
                    if not self.busy:
                        self.moves(False)
                    continue
                self.sound(*job)
            except Exception as e:
                if self.closed:
                    return
                trouble("звук:", e)
                time.sleep(1)
            finally:
                self.now = None
                if job:
                    self.done()

    def sound(self, talk, i, _, seconds, rings=0):
        if talk != self.talk:
            return
        for _ in range(60):
            if self.out.ready(i):
                break
            time.sleep(.05)
        self.hold(talk)
        if talk == self.talk:
            self.moves(True, self.out.player(i))
            self.out.play(i)
            end = time.time() + seconds + .12
            self.now = self.words.get(i, ""), time.time(), seconds
            self.rings[i] = end + rings if rings else 0
            while time.time() < end and talk == self.talk:
                if took := self.hold(talk, i):
                    end += took
                    self.now = self.now[0], self.now[1] + took, seconds
                time.sleep(.03)
            self.now = None
            if talk != self.talk:
                self.out.stop(i)

    def finish(self, limit, patient=True):
        """Wait until she has said everything. A pause does not count, except when she is leaving (not patient): then nobody may have to wait for her."""
        end = time.time() + limit
        while (self.busy or time.time() < max(list(self.rings.values()), default=0)) and not self.dead and (time.time() < end or patient and self.held):
            end += .05 if patient and self.held else 0
            time.sleep(.05)

    def close(self):
        self.closed = self.dead = True
        self.rest.set()
        self.stop()
        self.out.close()
        self.dir.cleanup()
