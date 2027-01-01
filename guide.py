"""«Как поставить такого же себе?»: she reads the real instructions of SoulKITx, README, SETUP and the manual, and leads a newcomer through them, one step at a time.

The texts lie beside the program, or, where it is a copy without them, in the history that renew.py keeps. She gets the sections that fit the question, whole and word for word: commands must not come from memory.
The tool is offered only while the talk is about it, and for a while after, see Talk."""
import pathlib, re, subprocess

import renew

NAME, STAYS = "read_manual", 25 * 60  # seconds after the last such word
LETTERS, SMALL = 4200, 2000  # so much she reads at once; a small mind
LANG = {"русская": "ru", "english": "en"}["русская"]
PAPERS = {"ru": ("README.ru.md", "SETUP.md", "docs/manual.md", "own_account/README.md", "CHANGELOG.md"), "en": ("README.md", "SETUP.md", "docs/manual.md", "own_account/README.md", "CHANGELOG.md")}[LANG]
WEIGHT = {"README.ru.md": 1.6, "README.md": 1.6, "SETUP.md": 1.1, "docs/manual.md": .8, "own_account/README.md": .8, "CHANGELOG.md": .5}  # what is written for newcomers comes first
CALLED = re.compile(r"установ|инсталл|скачать|скачива|настрои(?:ть|м)|настройк|инструкци|руководств|мануал|документаци|soul ?kit|соу?л ?кит|гитхаб|github|как (?:тебя|такого|такую|такое) (?:сделать|завести|запустить|поставить)|(?:завести|поставить) (?:себе |на )?(?:так(?:ого|ую)|своего) |так(?:ого|ую) же (?:ии|мыш|друг|персонаж)|(?:себе|мне) (?:так(?:ого|ую)|своего|свою) (?:же |ии|мыш|перс|друг|помощ)|что ты (?:умеешь|можешь)|твои (?:умения|возможности|функции)"
                    r"|\binstall|\bset ?up\b|\bdownload|\bmanual\b|\breadme\b|\binstructions?\b|(?:get|have|make|run) (?:one|an ai|a friend) like you|one like you|\bof my own\b|what can you do|your (?:skills|abilities|features)|how (?:are|were) you made|run you\b", re.I)
SKIP = set("как что это где для при или его она они мне меня себе себя тебя тебе the and for how what with you your this that can".split())


def called(text):
    return bool(CALLED.search(text))


class Talk:
    """Who is being led through it, and until when: «готово» or «ошибка» names nothing."""

    def __init__(self):
        self.who, self.until = None, 0

    def on(self, key, text, now):
        if called(text) or key == self.who and now < self.until:
            self.who, self.until = key, now + STAYS
            return True
        return False


def tool():
    return NAME, ("Инструкция к программе SoulKITx, на которой ты живёшь: установка, настройка, модели, Resonite, свой персонаж, умения и команды. Возвращает настоящий текст. Читай её каждый раз, прежде чем объяснять что-то из этого, и перед каждым новым шагом установки."), {
        "type": "object", "properties": {"question": {"type": "string", "description": "О чём прочесть, ключевыми словами по-русски и по-английски, например: «установка Linux setup install», «параметры запуска Steam launch options», «видеокарта модели graphics card»"}}, "required": ["question"]}


def note():
    """For her answer, while the talk is about it."""
    return ("Речь может идти об установке или об умениях твоей программы. Она называется SoulKITx, бесплатная и открытая: https://github.com/ValkaTR/soulkitx. Поставить её может каждый на свой компьютер, вместе с ней приходит персонаж Шорох; ты сама не копируешься, твоя память и твой характер остаются здесь. "
            "Помогаешь новичку с установкой, так: сначала прочти инструкцию инструментом read_manual. Спроси, какая у человека система (готовая установка есть только для Linux) и какая видеокарта. Потом веди по одному шагу за раз: скажи шаг, дождись «готово» или ошибки, и только тогда следующий. "
            "Команды, адреса и параметры переписывай из инструкции буква в букву, каждую на отдельной строке, чтобы их можно было скопировать; из памяти не пиши ни одной. Чего в инструкции нет, о том так и скажи и дай ссылку. Ошибку попроси прочесть целиком. Если человек спрашивал о другом, об этом не говори.\n")


def text(name):
    """One paper, or ""."""
    try:
        if (renew.HERE / "docs/manual.md").exists():
            return (renew.HERE / name).read_text(encoding="utf-8")
        if not renew.CACHE.exists():
            renew.fetch(False)
        return renew.git("show", f"refs/heads/{renew.BRANCH}:{name}", at=renew.CACHE)
    except (OSError, renew.Stuck, subprocess.CalledProcessError):
        return ""


def sections(name, text):
    """[(paper, heading with those above it, body)]"""
    out, path, body, code = [], [], [], False

    def close():
        if (b := "\n".join(body).strip()) and path:
            out.append((name, " › ".join(path[1:] or path), b))
        body.clear()
    for line in text.splitlines():
        code ^= line.startswith("```")
        if not code and (m := re.match(r"(#{1,4}) (.+)", line)):
            close()
            path[len(m[1]) - 1:] = [m[2].strip()]
        elif "[HUMAN_TEXT]" not in line and not line.startswith(("<img", "[![", "<p", "</p")):
            body.append(line)
    close()
    return out


def stems(text):
    return {w[:max(4, len(w) - 3)] if len(w) > 4 else w for w in re.findall(r"[\w-]{3,}", text.casefold().replace("ё", "е")) if w not in SKIP}


def plain(text):
    """Without the marks that are only for the eye."""
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"\*\*|(?m:^\|[-| :]+\|$)", "", text)).strip()


def look(question, small=False):
    """What she reads as the result."""
    words = stems(str(question or ""))
    all_ = [s for name in PAPERS for s in sections(name, text(name))]
    if not all_:
        return "Ошибка: инструкции сейчас не достать, GitHub не отвечает. Скажи об этом честно и дай ссылку https://github.com/ValkaTR/soulkitx, там всё написано."
    if not words:
        return "Ошибка: напиши в question, о чём прочесть."

    def fits(s):
        name, head, body = s
        h, b = stems(head), stems(body)
        near = lambda w, among: any(x.startswith(w) or w.startswith(x) for x in among)
        got = sum((4 if near(w, h) else 0) + (1 if near(w, b) else 0) for w in words)
        return got * WEIGHT[name] / (1 + len(body) / 12000)
    ranked = sorted(((fits(s), -n, s) for n, s in enumerate(all_)), reverse=True)
    ranked = [s for f, _, s in ranked if f > 0]
    if not ranked:
        return "В инструкции такого нет. Разделы: " + "; ".join(h for n, h, _ in all_ if n == PAPERS[0]) + "."
    room, out, rest = SMALL if small else LETTERS, [], []
    for name, head, body in ranked[:9]:
        body = plain(body)
        if len(out) < 3 and room > 300 and (len(body) <= room or not out):
            cut = body if len(body) <= room else body[:room].rsplit("\n", 1)[0] + "\n[дальше в этом разделе есть ещё]"
            out.append(f"## {head} ({name})\n{cut}")
            room -= len(cut)
        else:
            rest.append(head)
    return "\n\n".join(out) + ("\n\nЕщё об этом есть разделы: " + "; ".join(dict.fromkeys(rest[:5])) + "." if rest else "") + "\n\n[Это текст инструкции. Команды и адреса из него пиши буква в букву, по одному шагу за раз.]"
