"""What she knows about the world she lives in: world/ru.md and world/en.md, written by hand. The lines before the first heading are always in her mind. The rest is a list of topics,
"## name | words": one comes to her mind when a message has one of its words, for all of them together have no room there. A long word is met with other endings too, "=word" only as it is. The files are read anew when they change."""
import pathlib, re
import character

FOLDER = pathlib.Path(__file__).resolve().parent / "world"
YO = {0x451: 0x435}  # the letter most people do not type
MOST = 2  # topics for one message


def read(lang):
    """(what she always knows, [(topic, its words, text)])"""
    try:
        first, *rest = re.split(r"^## ", character.mine((FOLDER / f"{lang}.md").read_text()), flags=re.M)
    except (OSError, ValueError):
        return "", []
    out = []
    for part in rest:
        head, _, text = part.partition("\n")
        name, _, words = head.partition("|")
        out.append((name.strip(), [w.strip().casefold() for w in words.split(",") if w.strip()], " ".join(text.split())))
    return " ".join(first.split()), out


def about(text, lang):
    """The topics this message speaks of, for this answer alone."""
    said = " ".join(re.findall(r"\w+", (text or "").casefold().translate(YO)))
    hits = []
    for n, (name, words, what) in enumerate(read(lang)[1]):
        # a long word may have another ending
        met = sum(bool(re.search(rf"\b{re.escape(w[:-1] if len(w) > 3 else w)}\w{{0,3}}\b" if w.isalpha() and len(w) > 3 else rf"\b{re.escape(w.lstrip('='))}\b", said)) for w in (w.translate(YO) for w in words))
        if met:
            hits.append((-met, n, what))
    return "".join(f"Ты знаешь о своём мире: {what}\n" for _, _, what in sorted(hits)[:MOST])
