"""How the host took the answers of a character: ./reactions.sh

Nothing new is written down for this: the messages are in logs/, the buttons in clicks.jsonl, and this lays them side by side. So it also works for the days before it existed, and whatever
"forget me" has taken out is gone here, too. It reads only, and no character ever sees the result: it is for whoever works on one, and later for an exam or a training.

Only talks of the host alone with the character count. Answers that touch somebody else, secrets, and talks in which another person had a word are left out (see pairs).
Silence is counted by itself: it may mean that the answer was perfect, or that the kettle boiled.
"""
import argparse, collections, datetime, difflib, json, os, pathlib, re, sys

import tone

HERE = pathlib.Path(__file__).resolve().parent
ENGLISH = not (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").lower().startswith("ru")
WAITS = 600  # seconds: what comes later is no reaction any more
HEAD = re.compile(r"^\[[^\]\n]*\d{4}-\d\d-\d\d[^\]\n]*\]\s*", re.M)  # «[пятница 2027-01-01 08:54:43, голосом, Kot, твой хост] »
DONE = re.compile(r"^\s*\((?:[^()]|\([^()]*\))*\)\s*")  # «(молча показывает тебе картинку)»: done and not said
KINDS = {"corrected": ("поправил", "corrected"), "puzzled": ("не понял", "puzzled"), "asked again": ("спросил ещё раз то же", "asked the same again"), "stopped": ("«Стоп»", "\"Stop\""),
         "praised": ("похвалил", "praised"), "repeated": ("«Повторить»", "\"Repeat\""), "went on": ("говорил дальше", "went on talking"), "silent": ("промолчал", "said nothing")}
WRONG = re.compile(r"\bне ?правильно|\bневерно|\bты (?:меня |опять |снова )?(?:не (?:поняла?|понимаешь|расслышала?|услышала?)|ошиб\w+|перепутал\w*|забыла?|путаешь)|\bя (?:же )?(?:имел\w* в виду|не (?:об? этом|это|то) (?:спр\w+|прос\w+|говор\w+|сказал\w*))|"
                   r"\bя (?:же|ведь|уже) (?:тебе )?(?:сказал|говорил|просил)\w*|\bне (?:то|так|туда|это)[,.! ]|\bопять не\b|\bчто-то не так|\bне (?:работает|играет|получилось|видно|слышно)\b|\bты должн[аы]? был[аи]?|\b(?:that's|that is|you(?:'re| are)) (?:not (?:right|what|true)|wrong|mistaken)|\b(?:incorrect|you (?:misunderst\w+|misheard|forgot))\b|"
                   r"\bi (?:did not|didn['’]?t) (?:say|ask|mean)|\bi (?:meant|already (?:said|told|asked))\b|\bnot (?:that|like that|what i)\b", re.I)
NO = re.compile(r"^\W*(?:(?:не+т|no|nope)\b|не+\s*[,.!])[\s,.!-]*(?=\w)", re.I)  # «нет, это…», «не, …», but not «не знаю»
PUZZLED = re.compile(r"\bя (?:ничего )?не (?:понял\w*|понимаю)|\bчто происходит|\bв каком смысле|^\W*(?:что|чего|а|what|huh)\s*\?|\bi (?:don['’]?t|do not|didn['’]?t) (?:understand|get it)|\bwhat do you mean|\bwhat is going on", re.I)
GLAD = re.compile(r"\b(?:очаров\w+|ха-?ха\w*|ах-?ах\w*|хах\w*|лол|ржу|обожаю|красив\w*|мудр\w+|(?<!я )неплохо|интересн\w+|любопытно|офиген\w*|прелест\w*|именно так|угадал\w*|ты всё правильно|мне (?:\w+ )?(?:нравится|понравил\w+)|"
                  r"haha\w*|lol|beautiful|cute|funny|interesting|cool|i (?:like|love) (?:it|that|this)|exactly)\b|<3", re.I)
WEAK = re.compile(r"\b(?:конечно|разумеется|ну да|ага|of course|sure|yeah right|oh really)\b", re.I)  # agreement and not praise


def t(pair):
    return pair[ENGLISH]


def plain(text):
    """What was said, without the head of the message and without what was only done."""
    return DONE.sub("", HEAD.sub("", text, 1)).strip()


def rows(file):
    try:
        lines = file.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    for line in lines:
        try:
            d = json.loads(line)
            d["at"] = datetime.datetime.fromisoformat(d["time"]).timestamp()
        except (ValueError, KeyError, TypeError):  # the last line of a day on which the power failed
            continue
        yield d


def verdict(asked, answer, words):
    """What the next words of the host say about the answer: a key of KINDS."""
    if not words:
        return "went on"
    if WRONG.search(words):
        return "corrected"
    if PUZZLED.search(words):
        return "puzzled"
    if NO.search(words) and not answer.rstrip(" )*»\"").endswith("?"):  # after a question, no is only an answer
        return "corrected"
    bare = lambda s: " ".join(re.findall(r"\w+", s.casefold()))
    a, b = bare(asked), bare(words)
    if min(len(a), len(b)) > 7 and difflib.SequenceMatcher(None, a, b).ratio() > .75:
        return "asked again"
    cold = tone.NOT.search(words) or tone.COLD.search(words)
    good = tone.HEART.search(words) or tone.AWE.search(words) or GLAD.search(words) or tone.PRAISE.search(WEAK.sub("", words))
    return "praised" if good and not cold else "went on"


def pairs(home, now=None):
    """[{"time", "asked", "answer", "reaction", "words", "after"}] of one character, oldest first. after: seconds until the reaction."""
    now = now or datetime.datetime.now().timestamp()
    clicks = list(rows(home / "clicks.jsonl"))
    hosts = {c["id"] for c in clicks if c.get("host") and c.get("id")}
    log = sorted((r for f in sorted((home / "logs").glob("2*.jsonl")) for r in rows(f) if r.get("kind") in ("heard", "said", "overheard")), key=lambda r: r["at"])
    pressed = [c for c in clicks if c.get("host") and c.get("action") in ("stop", "repeat")]
    his = lambda r: r["kind"] == "heard" and r.get("id") in hosts and not r.get("secret") and len(HEAD.findall(r.get("text") or "")) <= 1
    out = []
    for i, r in enumerate(log[:-1]):
        said = log[i + 1]
        if not his(r) or said["kind"] != "said" or said.get("secret") or said.get("error") or not (said.get("text") or "").strip() or len(said.get("of") or ()) > 1:
            continue
        new = log[i + 2] if i + 2 < len(log) else None
        late = new["at"] - said["at"] if new else float("inf")
        if not new and now - said["at"] < WAITS:  # may still come
            continue
        button = next((c for c in pressed if r["at"] < c["at"] < min(new["at"] if new else float("inf"), said["at"] + WAITS)), None)
        d = {"time": r["time"], "asked": plain(r["text"]), "answer": said["text"].strip(), "words": "", "after": None}
        if late <= WAITS and not his(new):
            if not button:
                continue  # a secret, or somebody else came in: then silence says nothing about the answer
        elif late <= WAITS:
            d.update(words=plain(new["text"]), after=round(late))
        kind = verdict(d["asked"], d["answer"], d["words"]) if d["after"] is not None else "silent"
        if button and kind in ("went on", "silent"):  # words say more than a button
            kind = "stopped" if button["action"] == "stop" else "repeated"
        out.append({**d, "reaction": kind})
    return out


def short(text, most=150):
    text = " ".join(text.split())
    return text if len(text) <= most else text[:most - 1].rstrip() + "…"


def show(found, kind=None, most=5):
    """The table, and the newest examples of what is worth reading."""
    count, lines = collections.Counter(d["reaction"] for d in found), []
    words = len(found) - count["silent"]
    lines.append(t((f"Ответов хосту наедине: {len(found)}, из них с реакцией: {words}", f"Answers to the host alone: {len(found)}, with a reaction: {words}")))
    for k, names in KINDS.items():
        if count[k]:
            lines.append(f"  {t(names):<24}{count[k]:>5}" + ("" if k == "silent" else f"  {100 * count[k] / words:3.0f} %  " + "█" * round(30 * count[k] / words)))
    for k in [kind] if kind else ("corrected", "puzzled", "asked again", "stopped", "praised"):
        if some := [d for d in found if d["reaction"] == k][-most:]:
            lines.append(f"\n{t(KINDS[k])}:")
            for d in some:
                lines += [f"  {d['time'][:16].replace('T', ' ')}  {short(d['asked'], 110) or '…'}", f"    → {short(d['answer'])}"] + ([f"    ← {short(d['words'])}"] if d["words"] else [])
    return "\n".join(lines)


def main():
    import character
    p = argparse.ArgumentParser(prog="./reactions.sh", description=t(("Как хост принял ответы персонажа: по журналам на этом компьютере. Ничего не меняет.", "How the host took the answers of a character, from the logs on this computer. Changes nothing.")))
    p.add_argument("kind", nargs="?", choices=list(KINDS), metavar="KIND", help=t(("только одно: ", "only one of: ")) + ", ".join(KINDS))
    p.add_argument("--who", metavar="NAME", help=t(("другой персонаж из characters/", "another character from characters/")))
    p.add_argument("--days", type=int, help=t(("только последние дни", "only the last days")))
    p.add_argument("--most", type=int, default=5, help=t(("сколько примеров", "how many examples")))
    p.add_argument("--save", type=pathlib.Path, help=t(("всё в файл, строка на ответ; в нём личные разговоры", "everything into a file, one line for each answer; it holds private talks")))
    a = p.parse_args()
    if a.who and a.who not in character.everyone():
        sys.exit(t(("Есть: ", "There are: ")) + ", ".join(character.everyone()))
    found = pairs(character.ALL / (a.who or character.usual()))
    if a.days:
        since = datetime.datetime.now().timestamp() - 86400 * a.days
        found = [d for d in found if datetime.datetime.fromisoformat(d["time"]).timestamp() >= since]
    if not found:
        sys.exit(t(("Пока не о чем рассказать: в журналах нет разговоров хоста наедине с персонажем.", "Nothing to tell yet: the logs hold no talk of the host alone with the character.")))
    print(show(found, a.kind, a.most))
    if a.save:
        with os.fdopen(os.open(a.save, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in found)
        os.chmod(a.save, 0o600)


if __name__ == "__main__":
    main()
