"""What nobody can read: a wall of random letters and digits, or one word over and over (a key that got stuck). The character is told what it was and how much, not all of it: a small mind chokes on it."""
import re

LONG, TIMES, LETTERS = 120, 12, 24  # letters without a space; the same word in a row; the same letter in a row

WALL = re.compile(r"(?<!\S)(?!\w+://)[A-Za-z0-9+/=_.~|-]{%d,}(?!\S)" % LONG)  # a link is no junk
AGAIN = re.compile(r"(?<!\S)(\S{1,20})(?:\s+\1){%d,}(?!\S)" % (TIMES - 1))
STUCK = re.compile(r"([^\W\d_])\1{%d,}" % (LETTERS - 1))


def shorter(text):
    # only letters are left to look at: digits and signs would look like a sum to calculate
    text = WALL.sub(lambda m: f"{re.sub('[^A-Za-z]', '', m[0])[:8]}… [бессмысленный набор: {len(m[0])} знаков подряд]", text)
    text = AGAIN.sub(lambda m: f"{m[1]} {m[1]} {m[1]}… [и так {len(m[0].split())} раз подряд]", text)
    return STUCK.sub(lambda m: f"{m[1] * 8}… [одна буква {len(m[0])} раз подряд]", text)
