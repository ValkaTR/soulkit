"""Checks the blank files: they show every field, she takes nothing in them for a memory, and nothing that exists is touched. No model."""
import standin
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import blank, mind

def new():
    h = pathlib.Path(tempfile.mkdtemp()); (h / "config.json").write_text("{}"); (h / "soul.md").write_text("душа"); return mind.Soul("ollama", h)
STORES = ("beliefs", "wisdom", "healing", "sulks", "dictionary", "state")
def seen(I):
    d = {s: getattr(I, s).load() for s in STORES}; [d["state"].pop(k) for k in ("energy", "warmth", "at")]; return d

I = new(); before, system = seen(I), I.system()
made = blank.fill(I); home = I.home
assert {f"{s}.json" for s in STORES} < set(made) and {"diary.md", "trusted.json", "album/album.jsonl"} < set(made) and all((home / n).stat().st_mode & 0o77 == 0 for n in made)
assert seen(I) == before and not any(getattr(I, s).broken for s in STORES)  # the same as without the files
assert I.system() == system and I.people.trusted() == {} and I.album.entries() == [] and I.recall_talk() == 0 and I.chronicle.due() is None
assert not blank.fill(I)

# every field is there: what she writes herself has no other
read = lambda n: json.loads((home / n).read_text())
def keys(d): return set(d) if isinstance(d, dict) else set()
example = {"beliefs": read("beliefs.json")["questions"], "wisdom": read("wisdom.json")["lessons"], "healing": read("healing.json")["open"], "dictionary": read("dictionary.json")}
assert keys(example["beliefs"][0]) == keys(example["beliefs"][1]) and len(example["beliefs"]) == 1 + len(I.beliefs.load())
(home / "wisdom.json").write_text(json.dumps({"lessons": [{"text": "x", "confirmed": [1, 2, 3], "since": "2999-01-01"}], "past": []})); assert keys(I.wisdom.load()["lessons"][0]) == keys(example["wisdom"][0])
(home / "healing.json").write_text(json.dumps({"open": [{"text": "x", "at": ["2026-01-01"], "deep": True}], "healed": []})); assert keys(I.healing.load()["open"][0]) == keys(example["healing"][0])
(home / "dictionary.json").write_text(json.dumps([{"word": "x", "means": "y"}])); assert keys(I.dictionary.load()[0]) == keys(example["dictionary"][0])

# the example goes with the first real entry; a file that is there stays as it is, even a broken one
I = new(); (I.home / "wisdom.json").write_text("{oops"); assert "wisdom.json" not in blank.fill(I) and (I.home / "wisdom.json").read_text() == "{oops"
for s in ("beliefs", "healing", "sulks", "dictionary", "state"): getattr(I, s).save(getattr(I, s).load())
f = lambda n: json.loads((I.home / n).read_text())
assert all(x["q"] for x in f("beliefs.json")["questions"]) and f("healing.json") == {"open": [], "healed": []} and f("sulks.json") == {} and f("dictionary.json") == [] and f("state.json")["feeling"] is None and all(w["text"] for w in f("state.json")["wishes"])
print("BLANK OK")
