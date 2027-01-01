"""«Забудь меня»: everything Soul keeps about one person, wiped for good at that person's own word.

She asks first, and only a plain "да" from the same account within five minutes counts. Then these go: the profile with its secrets and the
secret diary, the pictures this person took, their part of the logs and of clicks.jsonl, and their name under her wisdom, beliefs and hurts
(the thoughts stay, without a source). What stays: the open diary, backups, and what others said about them.
forgotten.jsonl then says when somebody was forgotten and which diary entries mention them, by date and without a name, for tidying by hand.
"""
import datetime, json, os, re, threading, time
import character, recordings, trail
from wisdom import naming

ASK = re.compile(r"(?<!не )(?<!никогда )\bзабудь (?:меня|обо мне)\b|(?<!don't )(?<!don’t )(?<!dont )(?<!not )(?<!never )\bforget (?:about )?me\b", re.I)
YES = re.compile(r"\W*(?:да|точно|уверена?|подтверждаю|yes|yep|sure)(?:\W+(?:да|точно|уверена?|забудь|забывай|меня|пожалуйста|please|sure|forget|me))*\W*", re.I)
MINUTES = 5
CLICKS = threading.Lock()  # the ears write clicks.jsonl from their own thread


def rewrite(file, keep):
    """Drop the lines for which keep(line as dict) is false. Lines that cannot be read stay. In one step, so nothing is left half written. Returns how many went."""
    if not file.exists():
        return 0
    lines, out = file.read_text(encoding="utf-8").splitlines(), []
    for l in lines:
        try:
            d = json.loads(l)
        except ValueError:
            d = None
        if not isinstance(d, dict) or keep(d):
            out.append(l)
    if len(out) < len(lines):
        tmp = file.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.writelines(l + "\n" for l in out)
        os.replace(tmp, file)
    return len(lines) - len(out)


class Forget:
    def __init__(self, isk):
        self.isk, self.asked = isk, {}  # key -> when she asked whether they are sure

    def hears(self, who, text):
        """None: this is about something else. Otherwise ("ask" | "stranger" | "kept" | "done" | "failed", what she says)."""
        key = self.isk.people.key(who)
        sure = time.time() - self.asked.pop(key, 0) < MINUTES * 60
        if sure and YES.fullmatch(text):
            left = self.wipe(who, key)
            if left:
                print("забыла не всё:", *left, sep="\n  ", flush=True)
                return "failed", character.me.gender(f"Я попробовала всё забыть, но что-то не удалилось. Скажи об этом {character.HOST}: на компьютере видно, что именно осталось.")
            return "done", character.me.gender("Готово, я тебя забыла.") + " Если захочешь, познакомимся заново."
        if ASK.search(text):
            if not key:
                return "stranger", "Я не вижу твоего аккаунта, поэтому карточки у тебя нет. А чужую по одному имени я не удалю."
            self.asked[key] = time.time()
            n = sum(self.whose(e, who, key) for e in self.isk.album.entries()) if who.host else 0
            return "ask", (character.me.gender("Ты правда хочешь, чтобы я тебя забыла?") + " Я навсегда удалю твою карточку, всё, что ты мне доверил, твои снимки и записи наших разговоров. Вернуть это я не смогу. "
                           + (f"{character.CALLED}, это и {n} твоих снимков, и почти весь журнал отладки. " if who.host else "")
                           + f"В моём общем дневнике и в старых копиях строчки о тебе останутся, пока их не уберёт {character.HOST}. Если уверен, напиши «да».")
        return ("kept", "Хорошо, тогда помню дальше.") if sure and re.fullmatch(r"\W*(?:нет|не надо|не хочу|no|передумала?)\W*", text, re.I) else None

    def waits(self, who):
        """Whether she has just asked this person: then the next words are the answer, in whatever language."""
        return time.time() - self.asked.get(self.isk.people.key(who), 0) < MINUTES * 60

    @staticmethod
    def whose(e, who, key):
        return e.get("key") == key or bool(who.uid) and e.get("id") == who.uid

    def wipe(self, who, key):
        """Returns what could not be done; empty if all is gone."""
        isk, home, left = self.isk, self.isk.home, []

        def step(name, do):
            try:
                return do()
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
                left.append(f"{name}: {e!r}"[:300])

        def names():
            d = isk.people.load(key)
            return {n for n in (who.name, d["name"], *d["other_names"], *d["call"]) if n}
        known = step("имена", names) or {who.name}
        named = naming(known)

        # this conversation first, so that nothing is written anew from it
        isk.talk = [t for t in isk.talk if t["key"] != key]
        isk.keep()
        isk.confided = [c for c in isk.confided if c[0] != key]
        for job in [j for j in isk.people.pending if j[0] == key]:
            del isk.people.pending[job]
        for d in (isk.people.before, isk.doubts, isk.asked):
            d.pop(key, None)

        mine = [e["file"] for e in step("альбом", isk.album.entries) or [] if self.whose(e, who, key)]
        step("снимки", lambda: isk.album.remove(mine))
        step("журнал", lambda: [self.logs(f, who, key, named, set(mine)) for f in sorted((home / "logs").glob("*.jsonl"))])

        def clicks():
            with CLICKS:
                rewrite(home / "clicks.jsonl", lambda d: not (who.uid and d.get("id") == who.uid or who.host and d.get("host")))
        step("нажатия", clicks)
        step("записи голоса", lambda: recordings.Recordings(home).forget(who.uid, who.host))
        step("подаренные звуки", lambda: recordings.Recordings(home, "sounds").forget(who.uid, who.host))
        step("сделанные звуки", lambda: isk.lab.forget(who.uid, who.host))
        step("где была", lambda: trail.Trail(home).forget(key))
        step("мудрость", lambda: self.unname(isk.wisdom, key))
        step("убеждения", lambda: self.unname(isk.beliefs, key))
        step("обиды", lambda: isk.healing.unname(key))
        step("интонация", lambda: isk.voices.forget(key))
        step("шуточная обида", lambda: isk.sulks.unname(key))
        step("истории", lambda: isk.stories.forget(key, named))
        step("блокнотик", lambda: isk.notebook.forget(key))
        step("сообщения", lambda: isk.letters.forget(key, who))
        step("экзамен", lambda: isk.radio.exam.forget(key))
        step("уроки", lambda: isk.school.forget(key))
        step("словарь", lambda: isk.dictionary.unname(key))
        step("мемы", lambda: isk.memes.unname(key))
        step("места", lambda: isk.places.unname(key))
        step("инвентарь", lambda: isk.things and isk.things.forget(key, who.uid))

        def state():
            d = isk.state.load()
            for k in ("feeling", "thought", "interest"):
                if d[k] and named.search(json.dumps(d[k], ensure_ascii=False)):
                    d[k] = None
            isk.state.save(d)
        step("состояние", state)

        def diary():
            text = isk.diary.read_text() if isk.diary.exists() else ""
            at = [p.partition("\n")[0].strip() for p in re.split(r"^### ", text, flags=re.M)[1:] if named.search(p)]
            for file in (isk.chronicle.months, isk.chronicle.years):
                at += [p for p, e in isk.chronicle.read(file, 4 if file == isk.chronicle.years else 7).items() if named.search("\n".join(e))]
            with os.fdopen(os.open(home / "forgotten.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a") as f:
                f.write(json.dumps({"at": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "diary": at}, ensure_ascii=False) + "\n")
            print("забыла человека. В общем дневнике о нём записи от:", ", ".join(at) or "таких нет", flush=True)
        step("дневник", diary)
        step("карточка", lambda: (isk.people.tongues.pop(key, None), isk.people.file(key).unlink(missing_ok=True)))  # last: while it is there, a second try knows the names
        return left

    @staticmethod
    def logs(file, who, key, named, pictures):
        """Lines from now on say whose they are ("of"). Older ones without it are judged by whom she heard last, and by the names in them."""
        last = [False]

        def keep(d):
            if d.get("kind") == "heard":
                last[0] = bool(who.uid) and d.get("id") == who.uid or who.host and ", твой хост" in d.get("text", "").partition("] ")[0]
                return not last[0]
            if "of" in d:
                return key not in d["of"]
            if d.get("kind") == "said":
                return not last[0]
            if d.get("file") in pictures or who.uid and d.get("id") == who.uid or d.get("who") == who.name:
                return False
            return not last[0] and not named.search(json.dumps(d, ensure_ascii=False))
        return rewrite(file, keep)

    @staticmethod
    def unname(store, key):
        """Her lessons and beliefs stay, but no longer say from whom they came."""
        d = store.load()
        if store.broken:
            raise ValueError(f"{store.file.name} не читается")
        was = json.dumps(d)
        for x in d["lessons"] if isinstance(d, dict) else d:
            if "by" in x:
                x["by"] = [b for b in x["by"] if b["key"] != key]
            if x.get("with") == key:
                x["with"] = ""
            for m in x.get("moved", []):
                if m["key"] == key:
                    m["key"] = m["name"] = ""
        if json.dumps(d) != was:
            store.save(d)
