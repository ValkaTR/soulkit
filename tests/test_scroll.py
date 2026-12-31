"""Checks that a long answer follows her voice, and that she leaves it alone when somebody else scrolls. No model and no Resonite needed."""
import standin
import pathlib, sys, threading, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import mouth, pages, scroll

clock = [1000.0]
scroll.time = types.SimpleNamespace(time=lambda: clock[0], sleep=None)
scroll.Scroll.begin = lambda self: self  # the steps are made here


class World:
    """A window of ten rows of 60."""
    p, sets, looks, now = 0, 0, 0, {}

    def call(self, tool, ops):
        out = []
        for o in ops:
            i, m = o["args"].get("id", o["args"].get("target")), o["args"].get("members")
            if m:
                self.now[i] = m
                if i == "view":
                    self.p, self.sets = m["NormalizedPosition"]["y"], self.sets + 1
                out.append({})
            elif i == "view":
                self.looks += 1
                out.append({"result": {"members": {"NormalizedPosition": {"value": {"x": 0, "y": self.p}}}}})
            else:
                out.append({"result": {"value": {"size": {"y": 600 if i == "window" else self.tall()}}}})
        return {"results": out}

    def tall(self):
        return 60 * scroll.rows(self.now["text"]["Content"])

    def top(self):
        return self.p * max(0, self.tall() - 600)


w, say = World(), [()]
P = pages.Pages(w, "text", "number", "back", "forth", "close", "asked", window=("view", "sheet", "window"), voice=lambda: say[0])
S = P.scroll


def go(seconds, voice=None):
    """voice: (words, from, to), how much of them is said at the beginning and at the end"""
    n, fastest = round(seconds / .025), 0
    for i in range(n):
        if voice:
            say[0] = voice[0], voice[1] + (voice[2] - voice[1]) * i / n
        clock[0] += .025
        was = w.top()
        S.step(.025)
        fastest = max(fastest, abs(w.top() - was))
    say[0] = () if say[0] is not None else None
    return fastest


said = [f"Это предложение номер {i} о том, как мышка чинит старый приёмник и слушает далёкие станции." for i in range(14)]
whole = " ".join(said)
row = lambda i: scroll.part(whole, whole.index(said[i]) + len(said[i])) * w.tall() - w.top()  # where the end of a sentence stands in the window

# it does not run after what she writes
P.add(said[0])
for i in range(1, 14):
    P.more(" ".join(said[:i + 1])); go(.2)
assert w.p == 0
# it glides with her voice, never in jumps, and the words stay in the window
for i in range(8):
    assert go(4, (said[i], 0, 1)) <= scroll.FASTEST * .025 + 1e-6 and 0 < row(i) < 420, (i, row(i))
assert w.top() > 300
# somebody scrolls: she leaves it to them, also while the voice goes on
w.p = 0
go(4, (said[8], 0, 1)); go(8, (said[9], 0, 1))
assert w.p == 0
# back where she speaks: a while later they go on together, down to the end
w.p = S.p + .7
go(4, (said[10], 0, 1)); go(4, (said[11], 0, 1)); go(4, (said[12], 0, 1)); go(4, (said[13], 0, 1)); go(3)
assert w.p > .999
# quiet: she asks the world nothing
n = w.looks; go(5); assert w.looks == n
# a text that grows does not take the place away from a reader
P.add("начало"); P.more(whole); go(.5); w.p = .5; go(.5); was = w.top(); P.more(whole + " " + whole); go(.5)
assert abs(w.top() - was) < 1
# another page begins at the top, and so does one that is turned back to
P.add("Коротко."); assert w.p == 0; go(1); P.turn(-1); go(3); assert w.p == 0
# without a voice: at the pace of a reader, but only an answer that is new
say[0] = None; P.add(whole); go(5); assert w.p == 0; go(33); mid = w.p; assert 0 < mid < 1; go(80); assert w.p > .999
P.add("ещё"); go(1); P.turn(-1); go(60); assert w.p == 0
# one who scrolls while there is no voice is left in peace
P.add(whole + "!"); go(30); w.p = .1; go(60); assert abs(w.p - .1) < 1e-6
# it finds her words in the text: the next place where they stand, also behind marks and new lines
t = "Да. Вот *список*:\n- раз\n- два\nДа. Конец."
assert scroll.find(t, "Да.")[0] == 0 and scroll.find(t, "Да.", 5)[0] == t.rindex("Да") and scroll.find(t, "Вот список: раз")[0] == 4 and not scroll.find(t, "Хм") and not scroll.find(t, "...")
assert scroll.part("a\nb\nc\nd", 0) == .25 + 0 or 0 < scroll.part("a\nb\nc\nd", 0) < scroll.part("a\nb\nc\nd", 2) < scroll.part("a\nb\nc\nd", 6) <= 1
# where her voice is, and that it stands still in a pause
M = mouth.Mouth.__new__(mouth.Mouth); assert M.spot() == ()
mouth_time = mouth.time.time(); M.now = ("слова", mouth_time - 1, 4); assert M.spot()[0] == "слова" and .2 < M.spot()[1] < .3
M.held = mouth_time - .5; assert abs(M.spot()[1] - .125) < .01
print("ALL OK")
