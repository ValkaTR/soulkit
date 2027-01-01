"""Everything the mind of a character reads before it answers, on the screen: ./show_context.sh [words]

A character is not "there" between two messages. For each answer the program puts together one long text: who it is, where it is, what it remembers, which tools it has, the talk so far,
and at the very end what somebody has just said. This shows that text as it is when the character has just woken up. It is put together by the same code as in a real talk, only that
without words of yours nobody answers: the question is caught before it reaches the mind. With words it goes on: the mind thinks, uses its tools and answers, and all of that is shown, too.
The character does not notice: this works on a copy of the files, also while the character is awake, and the copy is thrown away.
"""
import argparse, atexit, contextlib, io, json, os, pathlib, shutil, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
ENGLISH = not (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").lower().startswith("ru")
SKIP = ("logs", "recordings", "body", "gear", "*.wav", "*.tmp")  # no part of what it reads
HEAVY = 300_000  # bytes: bigger pictures and sounds are not copied, only linked


class Caught(BaseException):
    """The question is complete. Not an Exception: nothing on the way may mistake it for a failure."""


class Silent(Exception):
    """The mind gave no answer."""


def t(ru, en):
    return en if ENGLISH else ru


def copied(source, now):
    """The characters once more in a folder of their own, so that nothing here can change them. now: with the talk that is not in the diary yet."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="context-"))
    folder.chmod(0o700)
    atexit.register(shutil.rmtree, folder, True)
    link = lambda a, b: os.symlink(a, b) if os.path.getsize(a) > HEAVY and not a.endswith((".json", ".jsonl", ".md", ".txt")) else shutil.copy2(a, b)
    shutil.copytree(source, folder / "characters", copy_function=link, ignore=shutil.ignore_patterns(*SKIP, *(() if now else ("talk.jsonl",))), ignore_dangling_symlinks=True)
    return folder / "characters"


class Stream:
    """The answer of Ollama on its way to the program, and each line of it to the reader, too."""

    def __init__(self, r, see):
        self.r, self.see = r, see

    def __enter__(self):
        self.r.__enter__()
        return self

    def __exit__(self, *a):
        return self.r.__exit__(*a)

    def __iter__(self):
        for line in self.r:
            with contextlib.suppress(ValueError, AttributeError):
                self.see(json.loads(line))
            yield line

    def __getattr__(self, name):
        return getattr(self.r, name)


class Reader:
    """Shows on the screen how an answer comes about: thoughts, tools, what they gave, words."""

    def __init__(self, out):
        self.out, self.part, self.seen, self.round = out, None, None, 0

    def say(self, text):
        self.out.write(text)
        self.out.flush()

    def title(self, text):
        self.part = None
        self.say(f"\n\n────── {text} ──────\n")

    def asked(self, body, kind, about):
        """The program turns to the mind: with the whole question at first, then with what its tools gave; or with a question of its own beside it."""
        messages = body["messages"]
        if kind != "said":
            self.title(t("ВОПРОС В СТОРОНУ", "A QUESTION BESIDE IT") + f" ({kind})")
            return self.say(str(messages[-1].get("content") or "").strip())
        self.round += 1
        if self.seen is None:
            self.say("\n".join(drawn(body, about)).strip() + "\n\n" + "#" * 120 + "\n")
        else:
            for m in [m for n, m in enumerate(messages) if n >= len(self.seen) or m != self.seen[n]]:
                if m["role"] == "tool":
                    self.title(t("ИНСТРУМЕНТ ОТВЕТИЛ", "THE TOOL ANSWERED") + f": {m.get('tool_name')}")
                    self.say(str(m["content"]).strip())
                elif m["role"] != "assistant":  # what it said itself stands above
                    self.title(t("ПРОГРАММА ПЕРЕСПРАШИВАЕТ", "THE PROGRAM ASKS AGAIN"))
                    self.say(str(m.get("content") or "").strip())
        self.seen = messages

    def heard(self, d):
        m = d.get("message") or {}
        for key, title in (("thinking", t("МЫСЛИ", "THOUGHTS")), ("content", t("СЛОВА", "WORDS"))):
            if m.get(key):
                if self.part != key:
                    self.title(title)
                    self.part = key
                self.say(m[key])
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            self.title(t("БЕРЁТ ИНСТРУМЕНТ", "TAKES A TOOL") + f": {f.get('name')}")
            given = f.get("arguments")
            self.say("\n".join(f"{k}: {v}" for k, v in given.items()) if isinstance(given, dict) else str(given))


def loaded(ask, c):
    """Whether this mind is in the memory already."""
    try:
        return any(x.get("name", "").removesuffix(":latest") == c["model"].removesuffix(":latest") for x in ask(c["host"], "/api/ps").get("models") or [])
    except (OSError, ValueError, KeyError):
        return False


def catch(words, who=None, by=None, mind_=None, reader=None):
    """(the body of the question, what the program knows about its size). Call it once in a program: it puts the real mind out of reach, unless there is a reader, who wants to see the answer, too."""
    import urllib.request
    import character, live, mind, models, people, tongue
    me = character.choose(who)
    first = character.choose(me.get("self_of")) if me.get("self_of") else me
    live.dress(first)
    got, kind, real, ask = {}, [], urllib.request.urlopen, {}

    def urlopen(r, *a, **k):
        at = getattr(r, "full_url", r)
        if at.endswith("/api/chat") and reader:
            reader.asked(json.loads(r.data), kind[-1] if kind else "?", about())
            return Stream(real(r, *a, **k), reader.heard)
        if at.endswith("/api/chat"):
            if kind[-1:] == ["said"]:
                got.update(json.loads(r.data))
                raise Caught
            raise OSError("nobody is asked here")  # a question beside the answer, for example how serious something is
        if not reader and at.endswith(("/api/generate", "/api/embed", "/api/pull", "/api/create")):
            raise OSError("nobody is asked here")
        return real(r, *a, **k)
    urllib.request.urlopen = urlopen

    def claude(cfg, system, messages, exact=False, trace=None):
        if kind[-1:] != ["said"]:
            raise mind.MindError("nobody is asked here")
        got.update(model=cfg["model"], messages=[{"role": "system", "content": system}, *messages], tools=[{"function": {"name": n, "description": d, "parameters": p}} for n, d, p in cfg.get("tools") or []])
        raise Caught
        yield

    soul = mind.Soul(mind_)
    selves = {"ru": soul, **live.other_selves(soul, mind_)}
    for lang in selves:
        m = tongue.family(lang).mind
        m.MINDS["claude"] = claude
        ask[lang] = m.Soul._ask

        def marked(self, k, *a, _real=ask[lang], **more):
            kind.append(k)
            return _real(self, k, *a, **more)
        m.Soul._ask = marked
    life = live.Desk(soul, {k: v for k, v in selves.items() if k != "ru"})
    life.become(me.get("tongue") if me is not first else tongue.of(words) or "ru")
    person = live.Who(live.console.WHO, people.CONSOLE)
    if by:
        person = known(life.isk.people, live.Who, by)
    about = lambda: {"name": character.me.name, "home": life.isk.home.name, "letters": life.isk.per_token, "room": life.isk.cfg[life.isk.mind].get("num_ctx")}
    c, began = life.isk.cfg["ollama"], time.time()
    if reader:
        if life.isk.mind != "ollama":
            reader = None  # that mind costs money: only the question is shown
        else:
            models.start(c)
            was = loaded(models.ask, c)
    try:
        before, trouble = len(life.isk.talk), None
        try:
            life.answer(live.datetime.datetime.now().astimezone(), person, words)
        except Exception as e:  # there is no panel here to show the answer on; what it said is remembered by then
            trouble = e
        if reader:
            new = life.isk.talk[before:]
            if not new:
                raise Silent(repr(trouble) if trouble else "")
            reader.title(t("ОТВЕТ, КАК ЕГО СЛЫШИТ ЧЕЛОВЕК", "THE ANSWER, AS PEOPLE HEAR IT"))
            reader.say(f"{new[-1]['answer'].strip() or t('(молчит)', '(keeps silent)')}\n\n{time.time() - began:.1f} {t('с', 's')}, {t('обращений к уму', 'questions to the mind')}: {reader.round}\n")
        elif trouble:
            raise trouble
    except Caught:
        pass
    finally:
        if reader and not was:  # as it was before
            models.put_away(c)
    return got, about()


def known(folk, Who, name):
    """Somebody the character has met, by the name in Resonite, or "host"."""
    import urllib.parse
    if name.casefold() in ("host", "хост", folk.host_name.casefold()):
        return Who(folk.host_name, None, True)
    for key in folk.keys():
        d = folk.load(key)
        if key != "host" and name.casefold() in {n.casefold() for n in (d["name"], *d["other_names"], *d["call"])}:
            return Who(d["name"], urllib.parse.unquote(key))
    sys.exit(t(f"Такого знакомого нет: {name}", f"Nobody of that name is known: {name}"))


def form(p, deep=1):
    """What a tool wants to be given, in words."""
    for name, x in (p.get("properties") or {}).items():
        kind = x.get("type", "")
        kind = "/".join(kind) if isinstance(kind, list) else kind
        yield "  " * deep + f"- {name}" + (f" ({kind})" if kind else "") + (t(", обязательно", ", required") if name in (p.get("required") or []) else "") + (": " + x["description"] if x.get("description") else "") \
            + (t("; одно из: ", "; one of: ") + ", ".join(map(str, x["enum"])) if x.get("enum") else "")
        for inner in (x, x.get("items") or {}):
            yield from form(inner, deep + 1)


def drawn(body, about):
    """The whole question as a person can read it."""
    line = lambda title, letters=None: "\n" + f"══════ {title}" + (f" · {t('букв', 'letters')}: {letters} " if letters else " ") + "══════"
    tools = [x["function"] for x in body.get("tools") or []]
    system, talk = body["messages"][0]["content"], body["messages"][1:]
    last, pictures = talk[-1], sum(len(m.get("images") or []) for m in talk)
    told = "\n\n".join("\n".join([f"● {x['name']}", "  " + x["description"], *form(x["parameters"])]) for x in tools)
    size = lambda text: round(len(text) / about["letters"])
    sizes = [(t("кто он, где он, что помнит", "who it is, where it is, what it remembers"), size(system)), (t("инструменты", "tools"), size(json.dumps(body.get("tools") or [], ensure_ascii=False))),
             (t("разговор до этого", "the talk so far"), sum(size(str(m.get("content") or "")) for m in talk[:-1])), (t("последнее сообщение", "the last message"), size(last["content"]))]
    whole = sum(n for _, n in sizes)
    yield line(t("КТО Я И ЧТО ПОМНЮ (system)", "WHO I AM AND WHAT I REMEMBER (system)"), len(system))
    yield system.strip()
    yield line(t("ИНСТРУМЕНТЫ", "TOOLS") + f": {len(tools)}", len(told))
    yield told or t("(никаких)", "(none)")
    yield line(t("РАЗГОВОР ДО ЭТОГО", "THE TALK SO FAR") + f": {len(talk) - 1}")
    yield "\n\n".join(f"{m['role']}> {m.get('content') or ''}" for m in talk[:-1]) or t("(пусто: персонаж только что проснулся)", "(empty: the character has just woken up)")
    yield line(t("ПОСЛЕДНЕЕ СООБЩЕНИЕ", "THE LAST MESSAGE"), len(last["content"]))
    yield f"{last['role']}> {last['content']}"
    yield line(t("ИТОГО", "ALTOGETHER"))
    yield f"{about['name']} ({about['home']}), {t('ум', 'mind')} {body['model']}" + (f", think: {body['think']}" if "think" in body else "")
    yield from (f"  {name:<44}≈ {n:>6} {t('токенов', 'tokens')}" for name, n in sizes)
    yield f"  {t('всего', 'in all'):<44}≈ {whole:>6} {t('токенов', 'tokens')}" + (f" {t('из', 'of')} {about['room']} ({100 * whole // about['room']} %)" if about["room"] else "") + (f" + {t('картинок', 'pictures')}: {pictures}" if pictures else "")
    if body.get("options"):
        yield "  " + ", ".join(f"{k}: {v}" for k, v in body["options"].items())


def main():
    ap = argparse.ArgumentParser(prog="show_context.sh", description=t("Показать всё, что ум персонажа читает перед ответом. Никто не отвечает, в памяти ничего не меняется.", "Show everything the mind of a character reads before it answers. Nobody answers, and no memory changes."))
    ap.add_argument("words", nargs="*", help=t("ваши слова: он подумает и ответит; без них только контекст на «привет»", 'your words: it thinks and answers; without them only the context for "hello"'))
    ap.add_argument("--who", help=t("id персонажа из characters/; без этого тот, кто назван в config.json", "id from characters/; without this whoever config.json names"))
    ap.add_argument("--from", dest="by", metavar="NAME", help=t("кто говорит: host или имя знакомого в Resonite; без этого неизвестный у консоли", "who speaks: host, or the Resonite name of somebody known; without this somebody unknown at the console"))
    ap.add_argument("--now", action="store_true", help=t("вместе с разговором, которого ещё нет в дневнике", "with the talk that is not in the diary yet"))
    ap.add_argument("--mind", choices=("ollama", "claude"))
    ap.add_argument("--no-answer", action="store_true", help=t("только контекст, даже если слова есть", "only the context, even with words"))
    ap.add_argument("--raw", action="store_true", help=t("точь-в-точь как уходит в Ollama (JSON)", "exactly as it goes to Ollama (JSON)"))
    a = ap.parse_args()
    os.environ["SOULKIT_OFFLINE"] = "1"
    os.environ["SOULKIT_CHARACTERS"] = str(copied(pathlib.Path(os.environ.get("SOULKIT_CHARACTERS") or HERE / "characters"), a.now))
    noise, reader = io.StringIO(), Reader(sys.stdout) if a.words and not a.no_answer and not a.raw else None
    with contextlib.redirect_stdout(noise):
        try:
            body, about = catch(" ".join(a.words) or t("привет", "hello"), a.who, a.by, a.mind, reader)
        except ValueError as e:
            sys.exit(str(e))
        except Silent as e:
            sys.exit("\n" + t("Ум не ответил.", "The mind did not answer.") + "\n" + noise.getvalue()[-1500:] + str(e))
    if reader and reader.seen is not None:
        return
    if not body:
        print(noise.getvalue()[-3000:], file=sys.stderr)
        sys.exit(t("Ум об этом не спрашивали: на такие слова отвечает сама программа.", "The mind was not asked: the program itself answers such words."))
    if a.raw:
        print(json.dumps(body, ensure_ascii=False, indent=1))
    else:
        print("\n".join(drawn(body, about)).strip())
        if reader:
            print("\n" + t("Этот ум облачный, каждый ответ стоит денег, поэтому он не отвечал.", "This mind is in the cloud and each answer costs money, so it was not asked."))


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except KeyboardInterrupt:
        sys.exit(130)
    except BrokenPipeError:  # | head
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
