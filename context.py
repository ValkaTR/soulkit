"""Everything the mind of a character reads before it answers, on the screen: ./show_context.sh [words]

A character is not "there" between two messages. For each answer the program puts together one long text: who it is, where it is, what it remembers, which tools it has, the talk so far,
and at the very end what somebody has just said. This shows that text as it is when the character has just woken up. It is put together by the same code as in a real talk, only that
nobody answers: the question is caught before it reaches the mind. Costs nothing, and the character does not notice: it works on a copy of the files, also while the character is awake.
"""
import argparse, atexit, contextlib, io, json, os, pathlib, shutil, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ENGLISH = not (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").lower().startswith("ru")
SKIP = ("logs", "recordings", "body", "gear", "*.wav", "*.tmp")  # no part of what it reads
HEAVY = 300_000  # bytes: bigger pictures and sounds are not copied, only linked


class Caught(BaseException):
    """The question is complete. Not an Exception: nothing on the way may mistake it for a failure."""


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


def catch(words, who=None, by=None, mind_=None):
    """(the body of the question, what the program knows about its size). Call it once in a program: it puts the real mind out of reach."""
    import urllib.request
    import character, live, mind, people, tongue
    me = character.choose(who)
    first = character.choose(me.get("self_of")) if me.get("self_of") else me
    live.dress(first)
    got, kind, real, ask = {}, [], urllib.request.urlopen, {}

    def urlopen(r, *a, **k):
        at = getattr(r, "full_url", r)
        if at.endswith("/api/chat"):
            if kind[-1:] == ["said"]:
                got.update(json.loads(r.data))
                raise Caught
            raise OSError("nobody is asked here")  # a question beside the answer, for example how serious something is
        if at.endswith(("/api/generate", "/api/embed", "/api/pull", "/api/create")):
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
    try:
        life.answer(live.datetime.datetime.now().astimezone(), person, words)
    except Caught:
        pass
    return got, {"name": character.me.name, "home": life.isk.home.name, "letters": life.isk.per_token, "room": life.isk.cfg[life.isk.mind].get("num_ctx")}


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
    ap.add_argument("words", nargs="*", help=t("что ему говорят; без этого «привет»", 'what is said to it; without this "hello"'))
    ap.add_argument("--who", help=t("id персонажа из characters/; без этого тот, кто назван в config.json", "id from characters/; without this whoever config.json names"))
    ap.add_argument("--from", dest="by", metavar="NAME", help=t("кто говорит: host или имя знакомого в Resonite; без этого неизвестный у консоли", "who speaks: host, or the Resonite name of somebody known; without this somebody unknown at the console"))
    ap.add_argument("--now", action="store_true", help=t("вместе с разговором, которого ещё нет в дневнике", "with the talk that is not in the diary yet"))
    ap.add_argument("--mind", choices=("ollama", "claude"))
    ap.add_argument("--raw", action="store_true", help=t("точь-в-точь как уходит в Ollama (JSON)", "exactly as it goes to Ollama (JSON)"))
    a = ap.parse_args()
    os.environ["SOULKIT_OFFLINE"] = "1"
    os.environ["SOULKIT_CHARACTERS"] = str(copied(pathlib.Path(os.environ.get("SOULKIT_CHARACTERS") or HERE / "characters"), a.now))
    noise = io.StringIO()
    with contextlib.redirect_stdout(noise):
        try:
            body, about = catch(" ".join(a.words) or t("привет", "hello"), a.who, a.by, a.mind)
        except ValueError as e:
            sys.exit(str(e))
    if not body:
        print(noise.getvalue()[-3000:], file=sys.stderr)
        sys.exit(t("Ум об этом не спрашивали: на такие слова отвечает сама программа.", "The mind was not asked: the program itself answers such words."))
    if a.raw:
        print(json.dumps(body, ensure_ascii=False, indent=1))
    else:
        print("\n".join(drawn(body, about)).strip())


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:  # | head
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
