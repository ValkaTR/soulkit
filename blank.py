"""Blank files for a character who has none yet, so that they can be opened and understood before life fills them. Called when somebody wakes up.

Only what is missing is made; a file that is there is never touched. Where a file holds a list, the blank one has a single empty example with every field in it.
Those who read the files pass over an entry without a text, so she never takes it for a memory, and it goes when she first writes something there.
A person's file in profiles/ appears when she meets them, and talk.jsonl only holds a talk that is not in the diary yet: neither has a blank."""
import json, os
import state


def templates(isk):
    """{file: its contents before anything has happened}"""
    who = {"key": "", "name": ""}
    hurt = {"text": "", "key": "", "at": [], "deep": False, "stage": 0, "steps": [{"at": "", "stage": 0, "thought": ""}], "last": "", "waits": 0, "sorry": False, "forgiven": False, "told": False}
    mind = isk.state.load()
    return {
        "beliefs.json": {"questions": [{"q": "", "view": "", "sure": 0, "last": "", "moved": [{"at": "", "thought": "", **who}], "was": [{"view": "", "until": ""}]}, *isk.beliefs.load()]},
        "wisdom.json": {"lessons": [{"text": "", "from": "", "by": [who], "with": "", "thanked": False, "since": "", "confirmed": [{"at": "", "how": ""}], "doubt": "", "was": [{"text": "", "until": ""}]}],
                        "past": [{"text": "", "until": "", "why": ""}]},
        "healing.json": {"open": [hurt], "healed": [{**hurt, "healed": ""}]},
        "sulks.json": {"": {"why": "", "since": "", "peace": "", "how": ""}},
        "dictionary.json": [{"word": "", "means": "", "by": who, "at": "", "aloud": False, "was": [{"means": "", "by": who, "at": ""}]}],
        "memes.json": [{"meme": "", "words": "", "sees": "", "from": "", "means": "", "fits": "", "taste": "", "by": who, "confirmed": False, "at": "", "files": [], "prints": [], "last": "", "rests": "", "laughs": 0, "was": [{"means": "", "by": who, "at": ""}]}],
        "places.json": [{"place": "", "phrase": "", "about": "", "world": "", "x": 0, "y": 0, "z": 0, "wide": False, "by": who, "at": "", "secret": False, "was": [{"x": 0, "y": 0, "z": 0, "at": ""}]}],
        "state.json": {**mind, "energy": round(mind["energy"], 3), "at": f"{state.now():%Y-%m-%dT%H:%M:%S%z}", "feeling": {"text": "", "why": "", "at": ""}, "thought": {"text": "", "at": ""}, "interest": {"text": "", "at": ""},
                       "wishes": [{"size": "", "text": "", "why": "", "since": "", "steps": [], "said": ""}, *mind["wishes"]]},
        "trusted.json": {},
        "stories.json": [{"id": 0, "title": "", "place": "", "mine": "", "with": {"": {"name": "", "as": "", "out": False}}, "past": [], "open": [], "began": "", "last": "", "on": False, "alone": False}],
        "letters.json": [{"to": "", "name": "", "from": "", "by": "", "text": "", "at": "", "secret": False, "tries": 0, "given": ""}],
        **dict.fromkeys(("diary.md", "diary_months.md", "diary_years.md", "clicks.jsonl", "forgotten.jsonl", "album/album.jsonl", "recordings/recordings.jsonl", "sounds/sounds.jsonl")),
    }


def fill(isk):
    """Returns the names of the files it made."""
    made = []
    for name, contents in templates(isk).items():
        file = isk.home / name
        try:
            if file.exists():
                continue
            file.parent.mkdir(mode=0o700, exist_ok=True)
            with os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                f.write("" if contents is None else json.dumps(contents, ensure_ascii=False, indent=2) + "\n")
            made.append(name)
        except OSError as e:  # she can live without them
            print("пустой файл", name, repr(e)[:200], flush=True)
    (isk.home / "profiles").mkdir(mode=0o700, exist_ok=True)
    return made
