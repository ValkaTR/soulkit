"""How often a character puts one of its faces, and how often it says one of its catchwords: dials.py, «Смайлы» and «Частота словечек».

"own" is as it was before: it decides for itself. Otherwise the program throws a dice for each answer and says the result right behind the words of the person, for a mind cannot count how often it did something. Both languages are here."""
import random, re

import character, smiley

FACES, WORDS = "faces_often", "catchwords_often"
OWN, NEVER, ALWAYS = "own", "never", "always"
CHANCE = {NEVER: 0, "rarely": .15, "sometimes": .35, "often": .7, ALWAYS: 1}
LADDER = list(CHANCE)
CHOICES = {OWN: ("как сама хочет", "as it likes", r"(?:как )?(?:сам\w?|сама)(?: (?:хочет|хочешь|решает|решай))?|own|as (?:it|you) likes?|auto|авто"), NEVER: ("никогда", "never", r"никогда|не надо|нет|выкл\w*|never|off|no"),
           "rarely": ("редко", "rarely", r"редко|rarely|seldom"), "sometimes": ("иногда", "sometimes", r"иногда|sometimes"), "often": ("часто", "often", r"часто|often"), ALWAYS: ("всегда", "always", r"всегда|постоянно|always")}
MORE, LESS = r"(?:по)?чаще|more(?: often)?", r"(?:по)?реже|less(?: often)?|more rarely"
SAYS = {"ru": {FACES: {True: "закончи ответ одним своим любимым смайлом", False: "в этом ответе обойдись без смайлов"}, WORDS: {True: "вставь в ответ дословно одно из своих словечек", False: "в этом ответе обойдись без своих словечек"}, "all": " [Подсказка программы, не слова человека: {}. О подсказке молчи.]"},
        "en": {FACES: {True: "end your answer with one of your favourite faces", False: "no faces in this answer"}, WORDS: {True: "put one of your catchwords into the answer, word for word", False: "none of your catchwords in this answer"}, "all": " [A hint from the program, not the person's words: {}. Do not mention the hint.]"}}


def step(now, more):
    """«чаще», «реже»"""
    if now not in LADDER:
        return "often" if more else "rarely"
    return LADDER[max(0, min(len(LADDER) - 1, LADDER.index(now) + (1 if more else -1)))]


def bans(said, lang):
    """Whether this hint wants no faces."""
    return SAYS["en" if lang == "en" else "ru"][FACES][False] in said


def hint(home, lang, faces=True, words=True, throw=random.random):
    """What stands behind the words of the person this time, or "". faces, words: whether it has any at all."""
    try:
        cfg = character.settings(home)
    except (OSError, ValueError):
        return ""
    s = SAYS["en" if lang == "en" else "ru"]
    out = [s[k][throw() < CHANCE[cfg[k]]] for k, has in ((WORDS, words), (FACES, faces)) if has and cfg.get(k) in CHANCE]
    return s["all"].format(", ".join(out)) if out else ""


class Without:
    """Takes the faces out of an answer while it is being written. It holds back the last word, for a face may come in pieces."""

    def __init__(self, on):
        self.on, self.held = on, ""

    def feed(self, piece, final=False):
        if not self.on:
            return piece
        text = self.held + piece
        cut = len(text) if final else max(text.rfind(" "), text.rfind("\n"), 0)
        while cut and not final and text[cut - 1] in " \n":  # the blank before a face goes with it
            cut -= 1
        self.held = text[cut:]
        return re.sub(r"[ \t]*" + f"(?:{smiley.FACE.pattern})", "", text[:cut])


def typed(rest):
    """Whether «/смайлы чаще» speaks of how often, and not of a face."""
    return bool(re.fullmatch("|".join([MORE, LESS, *(c[2] for c in CHOICES.values())]), rest.strip().casefold().replace("ё", "е"))) and rest.strip().casefold() != "нет"
