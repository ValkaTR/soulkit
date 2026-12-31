#!/usr/bin/env python3
"""Makes the folders of a new character, to be filled in by hand or by an AI of your choice.

  python3 tools/new_character.py fox Лис Fox он              a copy of the usual character to begin with: both languages, the same body and voice, nothing remembered
  python3 tools/new_character.py fox Лис Fox он --blank      only a Russian one, nearly empty: no body, no voice
  python3 tools/new_character.py --check fox                 whether the files can be read and nothing important is missing

Four words, in this order:
  fox    the name of the folder: small Latin letters, digits and -, no spaces
  Лис    the name in Russian; if there is none, the English one again
  Fox    the name in English
  он     он or она, he or she
Then edit soul.md and character.json in characters/fox_ru and characters/fox_en; with --blank in characters/fox.
The rules at the end of soul.md (what they believe in, how they speak, limits, care) are those of the usual character; the character above them is yours to write.
"""
import datetime, json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import names

HEAD = """# {name}

Ты {name} ({latin}). НАПИШИ ЗДЕСЬ: кто ты, как выглядишь, откуда взял{ся}. Ты живёшь в виртуальном мире Resonite. Тебя создал {host}.

## Он и она
- Ты {he}: {i}
- О других людях по умолчанию говори «он». Если человек говорит о себе в женском роде или просит называть себя иначе, сразу переходи на это.
- Как называть собеседника, написано в его карточке; если имени там нет, можешь один раз спросить.

## Характер
- НАПИШИ ЗДЕСЬ: три-пять строк. Что ты любишь, чего не любишь, как шутишь, о чём любишь говорить.

"""
WORDS = {"уверена": "уверен", "обязана": "обязан", "живая": "живой", "сама": "сам", "пришла": "пришёл", "рада": "рад"}


def make(id, name, latin, he, folder=character.ALL):
    home = folder / id
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", id) or he not in ("он", "она"):
        raise SystemExit(__doc__)
    if home.exists():
        raise SystemExit(f"characters/{id} уже есть, ничего не трогаю.")
    soul = character.source("soul.md").read_text()
    rules = soul[soul.index("## Во что ты веришь"):]
    if he == "он":
        rules = re.sub(r"\b(" + "|".join(WORDS) + r")\b", lambda m: WORDS[m[0]], rules)
    d = json.loads((character.ALL / "_template/character.json").read_text())
    d.update(name=name, latin=latin, gender=he, cases=[name] * 5)
    d["lines"]["greeting"] = d["lines"]["greeting"].replace("ИМЯ", name)
    home.mkdir()
    (home / "soul.md").write_text(HEAD.format(host="{host}", name="{name}", latin="{latin}", he=he, ся="ся" if he == "он" else "ась", i="«я пришёл», «я рад», «я сам»." if he == "он" else "«я пришла», «я рада», «я сама».") + rules)
    (home / "character.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    return home


BELIEFS = "## Во что ты веришь", "## What you believe in"  # from here on a soul holds rules
WORDS_OF_CODE = {"name", "full_name", "latin", "other_name", "host", "host_called"}
SHOWS = "skin.png", "freckles.png"  # of the body: what one would paint first


def copy(id, name, latin, he, folder=None, like=None):
    """Both selves like those of the usual character, under another name and as one of he and she. Returns their folders."""
    folder = folder or character.ALL
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", id) or he.lower() not in ("он", "она", "he", "she") or not (names.valid(name) and names.valid(latin)):
        raise SystemExit(__doc__)
    he, like = character.male(he), character.Character(like or character.usual())
    one = lambda text: re.sub(r"\{([^{}|\n]*)\|([^{}|\n]*)\}", lambda m: m[1 + he], text)
    ids = {"ru": like.id, **(like.get("selves") or {})}
    homes = {tongue: folder / f"{id}_{tongue}" for tongue in ids}
    for home in homes.values():
        if home.exists():
            raise SystemExit(f"characters/{home.name} уже есть, ничего не трогаю. (It is there already, nothing was changed.)")
    new = names.new(name, he, latin)
    for tongue, home in homes.items():
        old = character.ALL / ids[tongue]
        d = json.loads(one((old / "character.json").read_text()))
        d, swap = names.lay({**d, **({} if tongue == "ru" else {"tongue": tongue})}, new)
        for k in ("callsign", "selves", "self_of"):
            d.pop(k, None)
        d.update(gender=("он", "она")[not he] if tongue == "ru" else ("he", "she")[not he], born=str(datetime.date.today()))
        d.update({"selves": {k: h.name for k, h in homes.items() if k != "ru"}} if tongue == "ru" else {"self_of": homes["ru"].name, "also": [name]})
        home.mkdir(parents=True)
        (home / "character.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        (home / "soul.md").write_text(names.exchange(one((old / "soul.md").read_text()), swap))
    home = homes["ru"]
    voice = like.home / ("voice_he.wav" if he else "voice_she.wav")
    voice = voice if voice.exists() else like.home / "voice.wav"
    for file in (voice, voice.with_suffix(".txt")):
        if file.exists():
            shutil.copy(file, home / ("voice" + file.suffix))
    if (like.home / "body").is_dir():
        (home / "body").mkdir()
        look = like.home / "body/look.json"
        look = json.loads(look.read_text()) if look.exists() else {}
        (home / "body/look.json").write_text(json.dumps({"like": like.id, **look}, ensure_ascii=False, indent=2) + "\n")
        for file in (*SHOWS, "README.md"):  # its licence goes with it
            if (like.home / "body" / file).exists():
                shutil.copy(like.home / "body" / file, home / "body")
    return list(homes.values())


def wrong(home, like=None):
    """What is wrong with the files of one self, in words: a list, empty if all is well."""
    try:
        d = json.loads((home / "character.json").read_text())
    except (OSError, ValueError) as e:
        return [f"character.json cannot be read: {e}"]
    try:
        character.Character(home.name)
    except ValueError as e:
        return [str(e)]
    out, soul = [], (home / "soul.md").read_text()
    lines = d.get("lines")
    if not isinstance(lines, dict):
        out.append('character.json: "lines" is missing')
    else:
        out += [f'character.json: "{k}" in "lines" must be a list of phrases' for k in ("boops", "too_many_boops") if not (isinstance(lines.get(k), list) and lines[k] and all(isinstance(x, str) for x in lines[k]))]
        out += [f'character.json: "{k}" in "lines" must be one phrase' for k in ("greeting", "good_night") if not (isinstance(lines.get(k), str) and lines[k].strip())]
    out += [f'character.json: "{k}" is empty' for k in ("looks", "manner") if not (isinstance(d.get(k), str) and d[k].strip())]
    out += [f"soul.md: {{{w}}} means nothing here" for w in sorted(set(re.findall(r"\{([^{}|\n]*)\}", soul)) - WORDS_OF_CODE)]
    out += [f"{f}: still to be written: {n} x «{w}»" for f, text in (("soul.md", soul), ("character.json", json.dumps(d, ensure_ascii=False))) for w in ("НАПИШИ ЗДЕСЬ", "ИМЯ") if (n := len(re.findall(rf"\b{w}\b", text)))]
    like = character.Character(like or character.usual())
    if other := (like.get("selves") or {}).get(d.get("tongue")):
        like = character.Character(other)
    rules = (like.home / "soul.md").read_text()
    begin = max(rules.find(b) for b in BELIEFS)
    heads = re.findall(r"(?m)^## .+$", rules[begin:]) if begin >= 0 else []
    out += [f"soul.md: the part «{h[3:]}» is missing" for h in heads if h not in soul]
    if len(soul) > 1.5 * len(rules):
        out.append(f"soul.md is long: {len(soul)} characters, {len(rules)} are usual. It is read before every answer, so there is less room for the talk")
    return out


def check(id):
    """Says what is wrong with a character. Returns whether all is well."""
    homes = [character.ALL / i for i in character.everyone() if i in (id, f"{id}_ru", f"{id}_en")]
    if not homes:
        raise SystemExit(f"characters/{id}: nobody is there. There are: {', '.join(character.everyone())}")
    found = {h.name: wrong(h) for h in homes}
    for who, bad in found.items():
        print(f"{who}: " + ("well" if not bad else "\n  - " + "\n  - ".join(bad)))
    return not any(found.values())


if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--check" in sys.argv and len(words) == 1:
        sys.exit(not check(words[0]))
    if len(words) != 4:
        raise SystemExit(__doc__)
    if "--blank" in sys.argv:
        words[3] = {"he": "он", "she": "она"}.get(words[3].lower(), words[3])
        print(f"Готово: {make(*words)}\nЗаполни там soul.md и character.json (в cases имя по падежам, в kinds кто это), потом: ./start.sh --who {words[0]}")
    else:
        homes = copy(*words)
        print("Made:", *homes, sep="\n  ")
        print(f"Now soul.md and character.json in both are yours to change. Then:\n  python3 tools/new_character.py --check {words[0]}\n  ./start.sh --who {homes[0].name}")
