"""messenger.py: sent to another world to call somebody, and back with the answer. Nothing real is joined."""
import standin
import contextlib, io, json, os, pathlib, sys, tempfile, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import errand, keeper, live, messenger as M
with contextlib.redirect_stdout(io.StringIO()):
    end, os._exit = os._exit, lambda code: None
    from test_friends import Lives
    os._exit = end
RU, EN = M.SAYS["ru"], M.SAYS["en"]; MILA = "U-Mila"

# --- the words
for t, r in {"goto crystal park and call mila here please": ("crystal park", "mila", ""), "сходи в Crystal Park и позови Милу сюда": ("Crystal Park", "Милу", ""), "can you go to Crystal Park and check if Mila is there, call her here, then come back?": ("Crystal Park", "Mila", ""),
             "go to crystal park. check if mila is there. call her if she's there": ("crystal park", "mila", ""), "Душа, сходи в кристал парк, проверь там ли Мила, и позови её ко мне": ("кристал парк", "Мила", ""), "go to the crystal park, find Mila and tell her that we are playing D&D": ("crystal park", "Mila", "we are playing D&D"),
             "телепортируйся в Crystal Park и позови Милу сюда, скажи что мы играем в D&D": ("Crystal Park", "Милу", "мы играем в D&D"), "найди Милу и позови её сюда": ("", "Милу", ""), "позови сюда Мистера Кота": ("", "Мистера Кота", ""), "сходи в Crystal Park, если Мила там, позови её сюда и возвращайся": ("Crystal Park", "Мила", "")}.items():
    x = M.asked(t, ("Душа",)); assert x and (x["world"], x["who"], x["why"]) == r, (t, x)
for t in ("позови Милу", "позови меня к себе", "пригласи меня", "иди ко мне и позови Милу сюда", "телепортируйся к ёлке", "не ходи в Crystal Park и не зови Милу", "сходи в магазин и купи сыр", "let's go to the tree and call it home", "скажи Миле, что я зову", "иди домой", "обнови движок, потом телепортируйся ко мне", ""): assert M.asked(t) is None, (t, M.asked(t))
for a, b, ok in (("кристал парк", "<b>[EU] Crystal Park</b> 24/7", 1), ("кристалпарк", "Crystal Park", 1), ("crystal park", "Crystal Cave", 0), ("crystal park", "The Park", 0), ("lemonade", "[RU/EN] Lemonade on the Roof", 1), ("саншайн бич", "Sunshine Beach", 1), ("creator jam", "MMC Jam", 0)): assert (M.likeness(a, b) >= .6) == bool(ok), (a, b, M.likeness(a, b))
assert "Mila" in errand.told([{"call": {"who": "Mila"}}], "ru")

# --- the way
class Walks(Lives):
    def __init__(self, sessions, leaves=None):
        self.open, self.at, self.joins, self.lent, self.went, self.mute = sessions, "Stone Home", True, [], [], False
        self.inside = {"Stone Home": ["U-Host"], "Local": []}
        super().__init__(); self.went.clear()
        self.woke = 0
    def users(self): return [{"id": "U-Kamen", "isLocal": True, "name": "Kamen", "rootSlot": {"$ref": "me"}, "headPosition": {"x": 0, "y": 1, "z": 0}}] + [{"id": i, "name": i[2:], "present": True, "rootSlot": {"$ref": i}, "headPosition": {"x": 0, "y": 1, "z": 0}} for i in self.inside.get(self.at, [])]
    def ask(self, tool, **a):
        if tool == "session_info": return {"focusedWorld": self.at, "worlds": [{"name": "Stone Home", "isAuthority": True}, {"name": self.at, "isAuthority": self.at == "Stone Home"}]}
        if tool == "users": return {"users": self.users()}
        if tool == "session_find": return self.open is not None and {"sessions": self.open} or None
        if tool == "session_join": self.went.append(a["id"]); self.at = next(s["name"] for s in self.open if s["id"] == a["id"]) if self.joins else self.at; return {"joined": self.joins}
        if tool == "contact_leave": self.went.append("home"); self.at = a["world"]; return {"left": 1}
        return super().ask(tool, **a)
    def lend(self, wish): self.lent.append(wish) if not self.mute else None; return not self.mute
    def with_host(self): return "U-Host" in self.inside.get(self.at, [])
    def jump(self, goal): return "coming", None
    def visit_(self):
        if self.coming and self.with_host(): self.coming = 0; self.to_host()
    def dressed(self, world): return True
    def trip_(self, text, answer=None, steps=400):
        self.sent.clear(); self.told.clear(); self.lent.clear(); self.went.clear()
        self.trip = M.Trip(self, M.asked(text), "ru")
        for _ in range(steps):
            self.trip.step(); self.visit_(); self.t += 1
            if answer and self.trip.stage == self.trip.listen and self.trip.waited() == 5: (self.home / M.ANSWER).write_text(answer)
            if self.trip.done: break
        assert self.trip.done; self.trip = None; return self.sent[-1] if self.sent else next(w["tell"] for w in self.lent if "tell" in w)
hub = lambda *users, count=5, most=20: {"id": "S-hub", "name": "[EU] <b>Crystal Park</b>", "host": "x", "count": count, "most": most, "users": [{"id": u, "name": u[2:], "present": True} for u in users]}
quiet = contextlib.redirect_stdout(io.StringIO()); quiet.__enter__()
go = "сходи в Crystal Park и позови Милу сюда, скажи что мы играем в D&D"
k = Walks([hub("U-Kot", MILA), {**hub(), "id": "S-dogs", "name": "Crystal Cave"}]); k.inside[hub()["name"]] = [MILA, "U-Kot"]
t = k.trip_(go, "уже бегу!"); assert "Mila" in t and "Crystal Park" in t and "«уже бегу!»" in t and k.went == ["S-hub", "home"] and k.at == "Stone Home" and not k.state["friend"] and t.endswith("Теперь я снова с тобой!") and "нашла там Mila и передала" in t and not k.sent, (t, k.went)
w = k.lent[0]; assert w["to"] == MILA and w["world"] == hub()["name"] and "{host}" in w["say"]["ru"] and "мы играем в D&D" in w["say"]["ru"] and "Stone Home" in w["say"]["ru"] and "you are invited" in w["say"]["en"]
assert k.lent[-1] == {"world": "Stone Home", "tell": t, "lang": "ru"} and not k.report, "she says it aloud before the host, once"
assert "ждала ответа, но" in k.trip_(go) and k.went[-1] == "home"
# the list does not show the person: she goes and looks all the same, as the host has said
k.open = [hub("U-Kot")]; k.inside[hub()["name"]] = ["U-Kot"]; t = k.trip_(go); assert "найти там Милу не получилось" in t and "Передать твою просьбу я не смогла" in t and t.endswith("снова с тобой!") and k.went == ["S-hub", "home"], t; k.inside[hub()["name"]] = [MILA, "U-Kot"]; assert "нашла там Mila" in k.trip_(go), "and the list may be wrong"
k.open = [hub(MILA, count=20)]; assert "нет места" in k.trip_(go) and not k.went; k.open = []; assert "нет такого: «Crystal Park»" in k.trip_(go); assert "нигде не видно" in k.trip_("найди Милу и позови её сюда"); k.open = None; assert "McpLink" in k.trip_(go) and not k.went
k.open = [hub(MILA)]; assert k.trip_("найди Милу и позови её сюда", "ок").count("«ок»") and k.went[0] == "S-hub"
# what can go wrong there
k.joins = False; assert "Войти в мир" in k.trip_(go) and k.went == ["S-hub"]; k.joins = True
k.inside[hub()["name"]] = ["U-Kot"]; assert "найти там Милу не получилось" in k.trip_(go) and k.went[-1] == "home"; k.inside[hub()["name"]] = [MILA]; k.mute = True; assert "голос не сработал" in k.trip_(go) and k.went[-1] == "home" and k.sent, "then it is written in Contacts"; k.mute = False
# in this very world he only walks over
k.inside["Stone Home"].append(MILA); t = k.trip_(go, "да"); assert "прямо в этом мире" in t and "«да»" in t and "снова с тобой" not in t and not k.went and "Stone Home" not in k.lent[0]["say"]["ru"]
# from the Contacts tab
k = Walks([hub(MILA)]); k.inside[hub()["name"]] = [MILA]; k.write("сходи в Crystal Park и позови Милу сюда"); assert k.state["plan"][0]["call"]["who"] == "Милу"
k.ok = k.t; k.hurry = False; k.onward(); assert k.trip and not k.state["plan"]; k.asleep = True; k.trip = None; k.keep(plan=[]); k.write("сходи в Crystal Park и позови Милу сюда"); assert not k.state["plan"]
assert k.friend("сходи в Crystal Park и позови Кота сюда") is not None and not k.state["plan"], "only the host sends him"

# --- the mind: the first words of the one who was called go back with him
L = object.__new__(live.Life); said, home = [], pathlib.Path(tempfile.mkdtemp()); L.lang, L.flesh = "ru", types.SimpleNamespace(home=home); L.tell = lambda t, polite=False: said.append(t); L.isk = types.SimpleNamespace(people=types.SimpleNamespace(key=lambda w: w.uid)); mila, kot = live.Who("Mila", MILA), live.Who("Kot", "U-Kot")
assert not L.answers(mila, "привет"); L.sent_to = MILA, time.time(); assert not L.answers(kot, "я тут") and L.answers(mila, "иду!") and (home / M.ANSWER).read_text() == "иду!" and said == [RU["thanks"]] and not L.answers(mila, "а ещё")
L.sent_to = MILA, time.time() - 999; assert not L.answers(mila, "поздно")
H = object.__new__(live.House); H.real, H.outside, H.moving = True, True, False; H.selves = {"ru": types.SimpleNamespace(home=home)}; did = []
H.life = types.SimpleNamespace(asleep=False, rover=None, lang="en", w=types.SimpleNamespace(name="W", host="U-Host", call=lambda t: {"users": [{"id": MILA, "name": "Mila"}]}), leap=lambda g, who, u, a: did.append(("leap", who.uid)), turns_to=lambda who: did.append(("lang", who.uid)), become=lambda lang: did.append(lang), tell=lambda t, polite=False: did.append(t))
(home / keeper.LEAP).write_text(json.dumps({"world": "W", "to": MILA, "say": {"en": "Hi! {host} has sent me", "ru": ""}})); H.summoned(); assert did[:2] == [("lang", MILA), ("leap", MILA)] and "{host}" not in did[2] and did[2].endswith("has sent me") and H.life.sent_to[0] == MILA
(home / keeper.LEAP).write_text(json.dumps({"world": "W", "tell": "Готово!", "lang": "ru"})); H.summoned(); assert did[-2:] == ["ru", "Готово!"]
quiet.__exit__(None, None, None)
print("MESSENGER OK", flush=True)
os._exit(0)
