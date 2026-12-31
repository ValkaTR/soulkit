#!/usr/bin/env python3
"""Asks whose program this is and writes it into config.json. Safe to run again: what stands there is offered as the answer.

  tools/first_steps.py
  tools/first_steps.py --name NAME --id U-NAME [--called "Ann, Annie"] [--called-ru "Аня"] [--is he|she] [--character she|he] [--account host|own]     without questions"""
import argparse, datetime, json, pathlib, re, sys
SHE = [("{host} подарил тебе тело, и он твой друг", "{host} подарила тебе тело, и она твоя подруга"), ("{host} он: «ты обещал», «он сказал». Друзья зовут его {host_called}, и ты зовёшь его так", "{host} она: «ты обещала», «она сказала». Друзья зовут её {host_called}, и ты зовёшь её так"),
       ("Твой друг {host}, по-дружески {host_called}, подарил", "Твоя подруга {host}, по-дружески {host_called}, подарила"), ("gave you your body, and he is your friend", "gave you your body, and she is your friend"),
       ('{host} is a he: "he promised", "he said". His friends call him', '{host} is a she: "she promised", "she said". Her friends call her')]  # what the souls say about the host
ROOT = pathlib.Path(__file__).resolve().parents[1]


def put(text, key, value):
    """Changes one line of config.json and leaves the rest as it is, comments too."""
    new, n = re.subn(rf'(?m)^(  "{key}": ).*?(,?)$', lambda m: m[1] + json.dumps(value, ensure_ascii=False) + m[2], text, count=1)
    if not n:
        sys.exit(f"config.json has no line for {key}")
    return new


def account(root, id, own):
    """host: a creature in your world, made by the program that runs under your account. own: a user of Resonite with an account of their own; the settings for that come from own_account/. Returns what to say about it."""
    file, example = root / "characters" / id / "config.json", root / "own_account/config.example.json"
    now = json.loads(file.read_text()) if file.exists() else {}
    if not own:
        if now.get("body") == "user":
            file.write_text(json.dumps({**now, "body": "object", "resonite": {}}, ensure_ascii=False, indent=2) + "\n")
        return "Lives in the world you have open, under your account."
    if example.exists():  # what somebody has set already stays
        now = {**json.loads(example.read_text()), **{k: v for k, v in now.items() if k not in ("body", "resonite") or now.get("body") == "user"}}
    file.write_text(json.dumps({**now, "body": "user"}, ensure_ascii=False, indent=2) + "\n")
    return f"Has an account of their own: settings in characters/{id}/config.json, the other steps in own_account/README.md"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("--name", "--id", "--called", "--called-ru"):
        p.add_argument(a)
    p.add_argument("--is", dest="sex", choices=("he", "she"))
    p.add_argument("--character", choices=("he", "she"))
    p.add_argument("--account", choices=("host", "own"))
    a = p.parse_args()
    file = ROOT / "config.json"
    text = file.read_text()
    now = json.loads(text)
    quiet = bool(a.name)

    def ask(given, words, usual):
        return given if given is not None else usual if quiet else input(f"{words} [{usual}]: ").strip() or usual
    names = lambda s: [n.strip() for n in s.split(",") if n.strip()]
    name = ask(a.name, "Your name in Resonite", now["host_name"])
    id = ask(a.id, "Your user id (Settings or your profile page, begins with U-)", now["host_id"] if now["host_name"] == name else f"U-{name}")
    if not id.startswith("U-"):
        sys.exit("A user id begins with U-")
    called = {"ru": names(ask(a.called_ru, "What friends call you, in Russian letters, the usual name first (may stay empty)", ", ".join(now["host_called"]["ru"]))),
              "en": names(ask(a.called, "The same in Latin letters", ", ".join(now["host_called"]["en"])))}
    sex = ask(a.sex, "Do they say he or she about you?", now["host_is"])
    who = ask(a.character, "And your character, she or he? (voice, words and all; change it at any time with /he and /she in the console)", now["character_is"])
    way = ask(a.account, "How shall they come into Resonite? host: a creature in your world, under your account, on this computer (easy). own: a user with an account of their own, on a computer of their own", "" if quiet else "own" if (c := ROOT / "characters" / now["character"] / "config.json").exists() and json.loads(c.read_text()).get("body") == "user" else "host")
    for k, v in (("character_is", "he" if who.lower().startswith("h") else "she"), ("host_name", name), ("host_id", id), ("host_called", called), ("host_is", "she" if sex.lower().startswith("s") else "he")):
        text = put(text, k, v)
    json.loads(text)
    file.write_text(text)
    for f in ROOT.glob("characters/[a-z]*/config.json"):  # what /he and /she wrote there would come before it
        own = json.loads(f.read_text())
        if own.pop("character_is", None):
            f.write_text(json.dumps(own, ensure_ascii=False, indent=2) + "\n")
    for c in sorted(ROOT.glob("characters/[a-z]*/character.json")):  # they count their age from the day they first wake up at yours
        t = c.read_text()
        c.write_text(re.sub(r'"(born|since)": ""', rf'"\1": "{datetime.date.today()}"', t))
    for f in sorted(ROOT.glob("characters/[a-z]*/soul.md")):
        t = f.read_text()
        for he, she in SHE:
            t = t.replace(he, she) if sex.lower().startswith("s") else t.replace(she, he)
        f.write_text(t)
    if way:  # not asked and not said: it stays as it is
        print(account(ROOT, now["character"], way.lower().startswith("o")))
    print(f"config.json: {name} ({id}). Next: the mind, see SETUP.md")


if __name__ == "__main__":
    main()
