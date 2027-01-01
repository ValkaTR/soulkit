"""The interpreter: how it begins and ends, which way it translates, what a small mind mixes in; and what leaves the world with its user."""
import standin
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import avatar, translator as T

for t, a in (("будь нашим переводчиком", ("on", ())), ("переводи нам с русского на английский", ("on", ("ru", "en"))), ("translate for us", ("on", ())), ("be our translator", ("on", ())), ("хватит переводить", ("off",)), ("stop translating", ("off",)),
             ("как дела?", None), ("переведи слово кот на английский", None), ("я работаю переводчиком в банке", None)):
    assert T.asked(t) == a, (t, T.asked(t))
assert T.pair((), "будь") == ("ru", "en") and T.pair(("et",), "переводи") == ("ru", "et")
assert T.addressed("Мила, хватит", ["Мила"]) and not T.addressed("я видел Милу", ["Мила"])
I = T.Interpreter(); assert not I.on(); I.start(("ru", "en"), 100); assert I.on(200) and not I.on(100 + T.LASTS + 1) and I.langs is None
I.start(("ru", "en")); assert I.direction("a", "привет") == ("ru", "en") and I.direction("b", "hello") == ("en", "ru") and I.direction("b", "123") == ("en", "ru")
s, m, to = I.request("a", "привет, как ты?"); assert to == "en" and "привет" in m[0]["content"] and "before" not in s
I.done("Kot", "привет! ты давно играешь?", "hey! have you played for long?")
s, m, to = I.request("b", "yes, two years"); assert to == "ru" and "ты давно играешь" in s and "давно" not in m[0]["content"] and "давно" not in I.request("b", "yes", bare=True)[0]
# what is no translation
assert not I.strays("yes, two years", "да, два года") and not I.strays("ok", "хорошо")
assert I.strays("yes, two years", "Как и говорил:\nКот: привет! ты давно играешь?\n\nПеревод:\nда, два года") and I.strays("yes, two years", "Перевод: да") and I.strays("yes", "привет! ты давно играешь? да")
assert T.clean("Перевод: «да, два года»") == "да, два года"
assert "хватит переводить" in T.says("on", ("ru", "en")) and "stop translating" in T.says("on", ("ru", "en")) and T.card("ты умеешь переводить?", "ru") and not T.card("привет", "ru")


# her things leave together with her user, and a world that refuses is no harm
class W:
    did = []
    def call(self, tool, **a):
        self.did.append((tool, a)); return {"value": {"$ref": "ID7"}}
avatar.tie(W(), "IDA", None, "IDB")
assert [(a["slotId"], a["type"], a["members"]) for t, a in W.did if t == "attach_component"] == [(i, "DestroyOnUserLeave", {"TargetUser": "ID7"}) for i in ("IDA", "IDB")]
avatar.tie(None, "IDA")


# the whole way through her life: begin, translate, a mixed-in answer once more, by name, end
import types
import character, live, slips
L = live.Life.__new__(live.Life); did, answers = [], []
note = lambda what: lambda *a, **k: did.append((what, *a))
L.interpreter = T.Interpreter(); L.ears = True; L.mouth = types.SimpleNamespace(say=note("say"), held=False)
L.isk = types.SimpleNamespace(halt=False, can=lambda n: True, limits=types.SimpleNamespace(left=lambda w: False), stories=types.SimpleNamespace(inside=lambda k, t: False),
                              people=types.SimpleNamespace(key=lambda w: w.uid, load=lambda k: {"gender": "он"}, called=lambda *a: a[1]), translate=lambda s, m, k: iter([answers.pop(0)]))
L.pages = types.SimpleNamespace(newest={})
for n in ("turn_to", "carry", "waits", "bubble", "gesture", "tell"): setattr(L, n, note(n))
L.said = lambda now, who, text, voice: text; L.called = lambda who: ""
kot, sam = live.Who("Kot", "U-1", False), live.Who("Sam", "U-2", False)
says = lambda who, text: (did.clear(), L.translates(None, who, text, {}))[1]
assert not says(kot, "привет") and says(kot, "будь нашим переводчиком") and L.interpreter.on() and did[-1][0] == "tell"
answers[:] = ["Hi! How are you?"]; assert says(kot, "привет! как дела?") and [d[1] for d in did if d[0] == "say"] and ("bubble", "Hi! How are you?") in did
answers[:] = ["Kot: привет! как дела?\n\nПеревод:\nхорошо", "Хорошо."]; assert says(sam, "good") and ("bubble", "Хорошо.") in did and not answers and [d[1] for d in did if d[0] == "say"] == ["Хорошо."]
assert not says(kot, f"{character.me.name}, как ты?"), "called by name: that is for her"
answers[:] = [""]; assert says(sam, "hm") and ("bubble", T.FAILED) in did and not L.answering
assert says(sam, "stop translating") and not L.interpreter.on() and not says(sam, "good")
print("ok")
