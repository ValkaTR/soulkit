#!/usr/bin/env python3
"""Starts live.py. With "caretaker": true in config.json (now off) it also starts it again if the program broke, and then only in the terminal: into the world she goes when somebody presses F3.
After good night it stays and waits until somebody wakes them: see slumber() here, for a real user dream() in keeper.py. Ends with Ctrl+C, with the button «Выключить», or when live.py says that it cannot start at all. Started by start.sh; takes the same options as live.py."""
import argparse, datetime, json, os, pathlib, select, signal, subprocess, sys, termios, threading, time, urllib.request

import bedside, character, console

HERE = pathlib.Path(__file__).resolve().parent
URL = "http://localhost:7357/mcp"
LEFT, BROKE, ANEW, OVER, NEWER = 3, 4, 5, 6, 7  # see live.py
NOT_HIS = "Local", "Userspace"  # worlds that every Resonite has at first, while the Home still loads
BEAT, HANGS = HERE / ".beat", 20 * 60  # live.py touches this file; after so many seconds without it it hangs
PAUSES = 10, 30, 120, 600  # after failures in a row


def say(*a):
    print(f"[{datetime.datetime.now():%H:%M:%S}] смотритель:", *a, flush=True)


def ask(tool, _limit=20, **args):
    """An answer of the mod, or None while Resonite or the world is not ready, or after so many seconds."""
    q = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}
    try:
        r = urllib.request.Request(URL, json.dumps(q).encode(), {"Content-Type": "application/json"})
        a = json.load(urllib.request.urlopen(r, timeout=_limit))["result"]
        return None if a.get("isError") else json.loads(a["content"][0]["text"])
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return None


def knows(tool):
    """Whether the mod in the running Resonite has this tool: a new McpLink only works after its next start. True also when nobody answers: then something else is wrong."""
    try:
        r = urllib.request.Request(URL, json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode(), {"Content-Type": "application/json"})
        return any(t["name"] == tool for t in json.load(urllib.request.urlopen(r, timeout=20))["result"]["tools"])
    except (OSError, ValueError, KeyError, TypeError):
        return True


def world(own=False, host=None):
    """The world in front, once its owner stands in it. own: only one that this Resonite hosts, or one where the host is too, or the friend who has invited them. host: their id, or several."""
    host = {host} if isinstance(host, str) else {x for x in host or () if x}
    info = ask("session_info") or {}
    name = info.get("focusedWorld")
    if own and name in NOT_HIS:
        return None
    there = (ask("users", world=name) or {}).get("users", []) if name else []
    if own and not any(x["name"] == name and x.get("isAuthority") for x in info.get("worlds") or ()) and not any(u.get("id") in host for u in there):
        return None
    me = [u for u in there if u.get("isLocal")]
    return name if me and me[0].get("headPosition") else None


BARE = 90  # seconds after which his mind goes into the world also without his body


def dressed(name):
    """Whether his own avatar has arrived in this world. Until then Resonite shows a head and two gloves."""
    me = next((u for u in (ask("users", world=name) or {}).get("users", ()) if u.get("isLocal") and u.get("rootSlot")), None)
    return bool(me and (ask("find_slots", world=name, rootId=me["rootSlot"]["$ref"], namePattern="^Hips$", limit=1) or {}).get("matches"))


def beat():
    """live.py is still taking care of things."""
    try:
        BEAT.touch()
    except OSError:
        pass


def renewed(itself=False):
    """The newest code, see renew.py. Whatever happens there, she wakes up again. itself: only if she is to take updates without being asked. Returns whether something has changed."""
    try:
        import renew
        return (not itself or renew.auto() and not os.environ.get("SOULKIT_OFFLINE")) and renew.now(say)
    except Exception as e:
        say(f"не обновилась: {e!r}"[:300])
        return False


def switched(wish):
    """A switch on the board, while she sleeps: the other branch, or updates by herself. Returns whether it was one."""
    if wish not in ("engine branch", "engine auto"):
        return False
    import renew
    if wish == "engine auto":
        say("автообновление движка " + ("включено" if renew.auto(not renew.auto()) else "выключено"))
    else:
        b = renew.choose(renew.LATEST if renew.follows() == renew.STABLE else renew.STABLE)
        say("ветка обновлений: " + ("стабильная" if b == renew.STABLE else "разработка"))
    return True


class Caretaker:
    keeper = None  # looks after the Resonite of a real user, see keeper.py

    def __init__(self, options):
        self.options, self.child, self.end = options, None, threading.Event()

    def wait(self):
        """Until live.py ends. Meanwhile: the computer or a new Resonite shall start, so she says good night first; or the program hangs, so it is ended."""
        asked = None
        beat()
        while (code := self.child.poll()) is None:
            time.sleep(1)
            if self.keeper and (self.keeper.wants_reboot or self.keeper.wants_nap or getattr(self.keeper, "wants_engine", None)) and not asked:
                asked = time.time()
                self.child.terminate()
            try:
                still = time.time() - max(BEAT.stat().st_mtime, asked or 0)
            except OSError:
                still = 0
            if self.keeper and still > (300 if asked else HANGS):
                say("программа не отзывается, прерываю её")
                self.child.kill()
        return code

    def stop(self, sig, _):
        """Ctrl+C reaches live.py by itself; a plain kill is passed on. Either way she writes her diary first."""
        self.end.set()
        if sig == signal.SIGTERM and self.child and self.child.poll() is None:
            self.child.terminate()

    def run(self):
        failed, slept = 0, False
        while not self.end.is_set():
            started = time.time()
            console.remember()
            self.child = subprocess.Popen([sys.executable, "-u", HERE / "live.py", *self.options], env={**os.environ, "SOULKIT_BED": "1"})
            if self.end.is_set():  # asked to stop at this very moment
                self.child.terminate()
            code = self.wait()
            console.restore()
            if self.keeper and self.keeper.wants_reboot and not self.end.is_set():
                self.keeper.reboot()
                continue  # it did not work: awake again
            if self.keeper and self.keeper.wants_nap and not self.end.is_set():
                self.keeper.nap()
                if getattr(self.keeper, "both", False):  # Resonite and SoulKITx
                    self.keeper.both = False
                    renewed()
                    return ANEW
                continue
            if (wish := getattr(self.keeper, "wants_engine", None)) and not self.end.is_set():  # asked for in the Contacts tab
                self.keeper.wants_engine = None
                if wish == "engine new":
                    renewed()
                if wish != "engine off":
                    return ANEW
                code = 0
            if code == OVER and self.keeper:  # nobody sits at his computer to start him again: his engine is off, but the keeper goes on listening
                code = 0
            if code == NEWER and not self.end.is_set():
                renewed()
                return ANEW
            if code == ANEW and not self.end.is_set():
                return code
            if code == OVER:  # not even asleep: this program ends too
                return 0
            fresh = code == 0 and not self.end.is_set() and renewed(itself=True)
            if code == 0 and self.keeper and not self.end.is_set():
                if self.keeper.dream(self.end):
                    say("просыпается")
                    if fresh:
                        return ANEW
                    continue
                if getattr(self.keeper, "wish", None) and not self.end.is_set():  # a button on his board
                    if self.keeper.wish == "engine new":
                        renewed()
                    return ANEW
                if self.keeper.wants_reboot and not self.end.is_set():
                    self.keeper.reboot()
                    continue
            if (code == 0 or code == 1 and slept) and not self.keeper and not self.end.is_set():  # 1: somebody else is awake now, she has said so
                slept = self.slumber()
                if slept == ANEW:
                    return ANEW
                if slept and fresh:
                    return ANEW
                if slept:
                    continue
                code = 0
            if code in (0, 1, 2) or self.end.is_set():  # good night; or a message for a person to read
                return code
            if self.setting("caretaker", False) is not True:
                say("закончила. Разбудить снова: ./start.sh")
                return code
            failed = 1 if time.time() - started > 600 else failed + 1
            pause = PAUSES[min(failed, len(PAUSES)) - 1]
            say({LEFT: "Resonite или мир пропал", BROKE: "программа сломалась, подробности выше"}.get(code, f"программа внезапно закончилась ({code})") + f". Разбужу снова через {pause} с, в консоли.")
            self.end.wait(pause)
            self.options = [*(o for o in self.options if o != "--console"), "--console"]
        return 0

    def slumber(self):
        """She was wished good night. Her mind, her voice and their place on the graphics card are free now, and only this little program waits until somebody wakes her: Enter here, or a press on her body in the world for three seconds. A double click on her shows the power buttons, see bedside.Board. Returns whether she shall wake, ANEW for the button «Перезапустить»; False: the program ends, or nobody could wake her."""
        nest, board, keys = bedside.Nest(ask), bedside.Board(ask), False
        try:
            keys = os.isatty(sys.stdin.fileno()) and os.tcgetpgrp(sys.stdin.fileno()) == os.getpgrp()
            if keys:
                termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)  # what was typed before is no wish to wake her
        except (OSError, ValueError, AttributeError, termios.error):
            pass
        if not (keys or nest.root):
            return False
        say("спит. Разбудить: " + " или ".join((["Enter здесь"] if keys else []) + (["нажать на персонажа в мире и держать 3 секунды"] if nest.root else [])) + ". Выключить совсем: Ctrl+C")
        woken = False
        try:
            while not self.end.is_set() and not woken:
                if keys and select.select([sys.stdin], [], [], 0)[0]:
                    if os.read(sys.stdin.fileno(), 4096):
                        woken = True
                    else:  # the terminal is gone
                        keys = False
                        if not nest.root:
                            return False
                wish = board.look()
                if wish == "wake":
                    woken = True
                elif wish and not switched(wish):
                    say({"engine": "начинаю заново", "engine new": "смотрю, есть ли новая версия", "engine off": "выключаюсь"}.get(wish, wish))
                    if wish == "engine new":
                        renewed()
                    if wish != "engine off":
                        woken = ANEW
                        nest.stirs()
                        return ANEW
                    return False
                woken = woken or nest.look()
                if not woken:
                    self.end.wait(.2)
        finally:
            board.close()
            if not woken:
                bedside.clear(ask)
        if woken:
            say("просыпается")
            nest.stirs()
            self.options = [*(o for o in self.options if o != "--console"), *([] if nest.root else ["--console"])]  # she wakes where she fell asleep
        return woken

    @staticmethod
    def setting(name, usual):
        try:
            return json.loads((HERE / "config.json").read_text()).get(name, usual)
        except (OSError, ValueError):
            return usual


def whose(options):
    """(who is about to wake, their settings, the options), or None: a mistake in the options is for live.py to explain."""
    ap = argparse.ArgumentParser(add_help=False, exit_on_error=False)
    ap.add_argument("--who")
    ap.add_argument("--mind")
    ap.add_argument("--as", dest="as_", choices=tuple(character.ACCOUNTS))
    ap.add_argument("--console", action="store_true")
    try:
        a, rest = ap.parse_known_args(options)
        if rest:
            return
        if a.as_:
            os.environ["SOULKIT_AS"] = a.as_  # for live.py too
        me = character.choose(a.who)
        if me.get("self_of"):
            me = character.choose(me.get("self_of"))
        cfg = character.settings(me.home)
    except (argparse.ArgumentError, OSError, ValueError, KeyError):
        return
    return me, cfg, a


def welcome(options):
    """Who is about to wake, and whether everything they need is there."""
    if not (known := whose(options)):
        return
    me, cfg, a = known
    console.PINK = me.get("colour", console.PINK); console.HE = me.he
    console.welcome(me, {**cfg, **({"mind": a.mind} if a.mind else {})}, ask)


if __name__ == "__main__":
    console.start()
    if renewed(itself=True):
        os.execv(sys.executable, [sys.executable, "-u", str(HERE / "caretaker.py"), *sys.argv[1:]])
    c = Caretaker(sys.argv[1:])
    if (known := whose(sys.argv[1:])) and (known[1].get("resonite") or {}).get("command"):
        import keeper
        c.keeper = keeper.Keeper(known[0].home, known[1], say)
        c.keeper.prepare()  # his sound device has to be there before his voice
        c.keeper.start()
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, c.stop)
    if (code := c.run()) == ANEW:  # from the very beginning, with whatever is new in the files
        say("начинаю заново")
        os.execv(sys.executable, [sys.executable, "-u", str(HERE / "caretaker.py"), *sys.argv[1:]])
    sys.exit(code)
