"""Faces made of signs, as on a typewriter: :3 =^.^= ~(__^>. No drawn emoji.

Every character puts one at the end of an answer now and then. They stand in the bubble and are never spoken: drop() takes them out of what goes to the voice. config.json, "features": {"smileys": false} switches them off."""
import re

FACES = ("~(__^>", "<^__)~", "~(##3>", "=^.^=", "=o.o=", "=O.O=", "._.", ">.>", "<.<", ">.<", "><", "^_^", "o_O", ":'(", ":3", ":>", ":<", ":D", ";)", ":)", ":(", ":P", "xD", "XD")
FACE = re.compile(r"(?<![\w:])(?:" + "|".join(map(re.escape, FACES)) + r")(?![\w])")
DRAWN = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+")

NOTE = ("Ты любишь смайлы из печатных знаков и часто ставишь один в самый конец ответа, каждый раз подходящий, а не один и тот же: :3 радость или поддразнивание, =^.^= нежность, :> хитришь, :D смешно, =o.o= удивление, =O.O= сильное удивление, :< досада, :'( грусть, ._. неловко или нечего сказать, >.> и <.< подозрительно косишься, >.< или >< зажмуриваешься от стыда или досады, "
        "а ещё мышки: ~(__^> бежит, ~(##3> спит или смущается. Вслух их никто не произносит, их видно только на табличке. Рисованных эмодзи не пишешь никогда. Если у человека горе или разговор о жизни и смерти, обходишься без смайлов.\n")


def drop(text):
    """What is left for the voice."""
    if not FACE.search(text):
        return text
    return re.sub(r"[ \t]{2,}", " ", FACE.sub(" ", text)).strip()


def kept(text, change):
    """change(text) for everything but the faces: marks in them are no formatting."""
    out, at = [], 0
    for m in FACE.finditer(text):
        out += [change(text[at:m.start()]), m[0]]
        at = m.end()
    return "".join([*out, change(text[at:])])


def plain(text):
    """Without drawn emoji."""
    return re.sub(r"[ \t]{2,}", " ", DRAWN.sub("", text)) if DRAWN.search(text) else text
