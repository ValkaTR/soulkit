"""The buttons «Говорить» and «Говорить без ответа»: Soul listens to the one person who pressed it, and to nobody else, until they press «Готово», stop talking, or a minute is over.

The mod records (voice_start and so on, McpLink), hearing/server.py turns it into words, and the words go to her like a typed message, marked as spoken.
Nothing is recorded before the button is pressed. The button itself shows whom she hears, how loud, and how much time is left.
"""
import json, os, pathlib, re, select, subprocess, tempfile, threading, time
import character, features, models, recordings, tone
import hues
from trouble import trouble

HERE = pathlib.Path(__file__).resolve().parent
MOST, QUIET = 60, 6  # seconds: the longest recording; after so much silence it ends
PAUSE = 1.5          # after a recording the button does nothing for so long, so that a late «Готово» starts no new one
TWICE = .3           # and a second press this soon after the first is the same press
TAP = 1              # seconds: somebody who ends a recording sooner than that has only touched the button, and nothing happened
NEEDS_MB = 2500      # free graphics memory her hearing needs
FAINT = .01          # quieter than this at its loudest: the microphone is silent
START = 10           # so long she waits for the first sound: people look at the camera first
MUTED, SILENT, UNCLEAR = "без голоса: микрофон выключен", "без голоса: было тихо", "без голоса: слов не разобрать"  # why no words came, see together.py
IDLE, LISTENS, THINKS, DEAF, SMALL = "2f7f5a", "b03a44", "3a4690", "3b3f55", "3a4690"  # colours of the button; a red button always means: the microphone is recording now


class Hearing:
    """The program that turns sound into words. It is started again when it breaks."""

    def __init__(self, home):
        self.home, self.p, self.lock, self.closed = pathlib.Path(home), None, threading.Lock(), False

    def start(self):
        cfg = character.settings(self.home)
        (self.home / "logs").mkdir(mode=0o700, exist_ok=True)
        with (self.home / "logs/hearing.log").open("w") as log:
            self.p = subprocess.Popen([HERE / "hearing/.venv/bin/python", HERE / "hearing/server.py", *filter(None, models.ears(cfg.get("hearing_model"))[:1])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True, start_new_session=True,
                                      env={**os.environ, **({"CUDA_VISIBLE_DEVICES": ""} if cfg.get("hearing_on") == "cpu" else {})})  # on the processor, where the graphics card has no room
        if self.closed:
            self.p.kill()
        self.answer(120)

    def answer(self, limit):
        if not select.select([self.p.stdout], [], [], limit)[0]:
            raise RuntimeError("the hearing program hangs")
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("the hearing program ended")
        return json.loads(line)

    def ready(self):
        with self.lock:
            if not self.p or self.p.poll() is not None:
                self.start()

    def anew(self, room):
        """Begins again with the model that the settings name now; whoever speaks meanwhile only waits a little longer. RuntimeError: it does not work."""
        with self.lock:
            self.stop()
            if not room():
                raise RuntimeError("no room on the graphics card")
            self.start()

    def hear(self, wav):
        """{"text", "speech", "seconds"}. After a failure it tries once more from the beginning."""
        with self.lock:
            for last in (False, True):
                try:
                    if not self.p or self.p.poll() is not None:
                        self.start()
                    self.p.stdin.write(json.dumps({"wav": str(wav)}) + "\n")
                    self.p.stdin.flush()
                    r = self.answer(60)
                    if "error" in r:
                        raise RuntimeError(r["error"])
                    return r
                except (OSError, RuntimeError, ValueError) as e:
                    trouble("слух сбился:", e, 300)
                    self.stop()
                    if last or self.closed:
                        raise

    def stop(self):
        if self.p:
            self.p.kill()
            self.p.wait(5)

    def close(self):
        self.closed = True
        self.stop()


PROTOGEN = re.compile(r"\b(?:п[ао]т[ао]|прот[ао])(ген(?:а|у|ом|е|ы|ов|ам|ами|ах)?)\b|\bpathogen(s?)\b", re.I)
ILL = re.compile(r"болезн|боле[юе]|бактери|вирус|инфекц|микроб|иммун|зараз|врач|медиц|биолог|disease|illness|bacteri|virus|infect|microb|immun|medic|biolog", re.I)


def meant(text):
    """What was heard, with a word put right that the speech model does not know: here «патоген» is a protogen, unless somebody speaks of illness."""
    if ILL.search(text):
        return text
    big = lambda m, word: word.capitalize() if m[0][0].isupper() else word
    return PROTOGEN.sub(lambda m: big(m, "прото" + m[1].lower() if m[1] else "protogen" + (m[2] or "").lower()), text)


def ends(left):
    """What a send button says while its press would end the recording."""
    return f"Готово\n{left} с"


def mute(s):
    """Whether their microphone is off. Not once they were heard: with push-to-talk it may be off whenever the key is up."""
    return s["voiceMode"] == "Mute" and s.get("peak", 0) < FAINT


def words(s):
    """What the button says while she listens."""
    if mute(s):
        return f"Включи микрофон, {s['name']}!\nОсталось {max(0, round(s['left']))} с. Нажми, когда закончишь"
    n = min(5, round((s["level"] ** .5) * 5))
    return f"Слушаю: {s['name']}   {'●' * n}{'○' * (5 - n)}\nОсталось {max(0, round(s['left']))} с. Нажми, когда закончишь"


def on_screen(level, muted):
    """And on the screen of her camera."""
    n = min(5, round((level ** .5) * 5))
    return "Включи микрофон!" if muted else f"Говори! {'●' * n}{'○' * (5 - n)}"


def few_words(s):
    """The same on the small button."""
    n = min(5, round((s["level"] ** .5) * 5))
    return f"{s['name']} {'●' * n}{'○' * (5 - n)}\n" + ends(max(0, round(s["left"])))


class Listener:
    def __init__(self, w, label, tint, home, heard, say, hearing=None, over=lambda who: None, also=lambda colour, left: None, small=None):
        """label, tint: ids of the button's text and colour. heard(who, text, voice): what somebody said. say(text): a hint for the bubble.
        over(who): the recording has ended, after heard() if there were words. also(colour, seconds left): the button looks different now, for others that go with it.
        small: ids of the text and colour of «Говорить без ответа». The button that was pressed shows the recording, the other one stays as it is."""
        self.small, self.quiet, self.shown_small = small, False, None  # quiet: the present recording began with the small one
        self.over_, self.also, self.left, self.level, self.muted, self.missed = over, also, 0, 0, False, None  # muted: the microphone of whom she hears is off in Resonite; missed: why the last recording brought no words
        self.w, self.label, self.tint, self.home, self.heard, self.say = w, label, tint, home, heard, say
        self.hearing = hearing or Hearing(home)
        self.lock = threading.Lock()
        self.who, self.since, self.over, self.done, self.closed, self.shown = None, 0, 0, False, False, None  # who: whom she hears now; over: when the last one ended

    def show(self, text, colour):
        """The button that was pressed. A failure here must not end a recording."""
        small = self.quiet and self.small
        if (text, colour) != (self.shown_small if small else self.shown):
            try:
                self.paint([(*(small or (self.label, self.tint)), text, colour)])
                if small:
                    self.shown_small = text, colour
                else:
                    self.shown = text, colour
                self.also(colour, self.left)
            except Exception as e:
                trouble("кнопка «Говорить»:", e)

    def paint(self, buttons):
        self.w.call("run_batch", ops=[o for label, tint, text, colour in buttons for o in (
            {"tool": "update_component", "args": {"id": label, "members": {"Content": text}}},
            {"tool": "update_component", "args": {"id": tint, "members": {"Tint": hues.made(colour)}}})])

    def rest_small(self, colour):
        """The small button while nobody uses it."""
        look = "Говорить\nбез ответа", colour
        if self.small and look != self.shown_small:
            try:
                self.paint([(*self.small, *look)])
                self.shown_small = look
            except Exception as e:
                trouble("кнопка «Говорить без ответа»:", e)

    def idle(self):
        was, self.quiet = self.quiet, False
        self.rest_small(SMALL)
        self.show("Говорить", IDLE)
        if was:  # the big button has not changed, but those that go with it must know that the recording is over
            self.also(IDLE, self.left)

    def deaf(self):
        self.quiet = False
        self.rest_small(DEAF)
        self.show("Говорить: сейчас не слышу", DEAF)

    def again(self):
        """Her language has changed. While she listens the button is drawn all the time anyway."""
        was, self.shown, self.shown_small = self.shown, None, None
        if was and was[1] in (IDLE, DEAF):
            if self.who and self.quiet:  # the small one is busy: only the big one is drawn anew
                try:
                    self.paint([(self.label, self.tint, "Говорить", IDLE)])
                    self.shown = "Говорить", IDLE
                except Exception as e:
                    trouble("кнопка «Говорить»:", e)
            else:
                self.idle() if was[1] == IDLE else self.deaf()
        elif was and self.small:
            self.rest_small(SMALL)

    def wake(self, room):
        """Get ready. room(): whether the graphics card has room for it."""
        try:
            if not room():
                raise RuntimeError("no room on the graphics card")
            self.hearing.ready()
            print("слух готов", flush=True)
            self.idle()
        except Exception as e:
            if not self.closed:
                print("без слуха:", repr(e)[:300], "(подробности в logs/hearing.log)", flush=True)
                self.closed = True
                self.deaf()

    @staticmethod
    def same(a, b):
        return a.host and b.host or bool(a.uid) and a.uid == b.uid or not a.uid and not b.uid and a.host == b.host and a.name == b.name

    def press(self, who, quiet=False):
        """Somebody pressed one of the two buttons, quiet: the small one. Returns whether she begins to listen."""
        with self.lock:
            now = time.time()
            if self.closed or now - self.over < PAUSE:
                return False
            if self.who:
                if self.same(self.who, who) and now - self.since > TWICE:
                    self.done = True
                return False  # somebody else's press does not cut anybody off
            self.who, self.since, self.done, self.quiet = who, now, False, bool(quiet and self.small)
        threading.Thread(target=self.listen, args=(who,), daemon=True).start()
        return True

    def rests(self, who):
        """Whether this press only comes a little late: the recording has just ended."""
        return not self.closed and time.time() - self.over < PAUSE

    first = None  # curious.py: what has to end before the microphone of anybody can open

    def listen(self, who):
        said = self.missed = None
        try:
            if self.first:
                self.first()
            with tempfile.TemporaryDirectory(prefix="soulkit_ears_") as d:
                said = self.record(who, pathlib.Path(d) / "voice.wav")
        except Exception as e:
            trouble("не расслышала:", e, 300)
            if not self.closed:
                self.say("Ой, не получилось тебя услышать. Попробуй ещё раз или напиши мне.")
        finally:
            if not self.closed:
                self.idle()
            with self.lock:
                self.who, self.over = None, time.time()
        if said and not self.closed:
            self.heard(who, *said)
        if not self.closed:
            self.over_(who)

    def record(self, who, wav):
        """Returns (text, what is known about the recording), or None if there was nothing to hear."""
        local = who.host and getattr(self.w, "host", None) is None  # the host sits at this computer, unless she is a user herself
        s = self.w.call("voice_start", user="local" if local else who.uid or who.name, maxSeconds=MOST)
        kept = False
        try:
            if not local and (s["userId"] or None) != (who.uid or None):  # only the one who pressed
                raise RuntimeError("somebody else's voice")
            while s["listening"] and s["quietFor"] < (QUIET if s["peak"] >= FAINT else START) and not self.done and not self.closed:
                self.left, self.level, self.muted = max(0, round(s["left"])), s["level"], mute(s)
                self.show((few_words if self.quiet else words)({**s, "name": who.name}), LISTENS)
                time.sleep(.2)
                s = self.w.call("voice_status", world=None)
            if self.closed:
                return None
            self.show("Разбираю слова...", THINKS)
            s = self.w.call("voice_stop", world=None, path=str(wav))
            kept = True
        finally:
            if not kept:
                self.w.call("voice_stop", world=None, discard=True)
        if s["ended"] in ("user left", "user blocked") or self.done and s["seconds"] < TAP:
            return None
        if s["peak"] < FAINT:
            print(f"тишина от {who.label()}: {s['voiceMode']}, {s['seconds']} с", flush=True)
            self.missed = MUTED if s["voiceMode"] == "Mute" else SILENT
            self.say(character.me.gender("Я ничего не услышала. ") + ("У тебя выключен микрофон в Resonite." if s["voiceMode"] == "Mute" else "Проверь, пожалуйста, микрофон, или напиши мне."))
            return None
        try:
            r = self.hearing.hear(wav)
        except Exception as e:
            r = {"error": repr(e)[:300]}
        file = None
        if character.settings(self.home).get("keep_recordings", True):
            try:
                file = recordings.Recordings(self.home).add(wav, who.name, who.uid, who.host, {"level": s["peak"], "lost": s["lostSamples"], "mode": s["voiceMode"], "ended": s["ended"], **r})
            except OSError as e:  # a full disk must not make her deaf
                trouble("запись не сохранилась:", e)
        if "error" in r:
            raise RuntimeError(r["error"])
        how = tone.measure(wav, r["text"]) if features.on(character.settings(self.home), "tone") else None  # now: the recording may be gone in a moment
        text = meant(" ".join(r["text"].split())[:2000])
        if not text:
            self.missed = UNCLEAR
            self.say(character.me.gender("Я слышала тебя, но не разобрала слов. Скажи ещё раз, пожалуйста."))
            return None
        return text, {"recording": file, "speech": r["speech"], "seconds": r["seconds"], "peak": s["peak"], "lost": s["lostSamples"], **({"tone": how} if how else {})}

    def close(self):
        """She sleeps or leaves: whatever is being recorded is thrown away."""
        self.closed = True
        for _ in range(20):
            if not self.who:
                break
            time.sleep(.1)
        self.hearing.close()
