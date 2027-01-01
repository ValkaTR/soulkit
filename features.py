"""What a character can do, as switches. One program serves all characters: whoever has a smaller mind, or no need of something, has it switched off in the own config.json:

  "features": {"plots": false, "teacher": false}

What is not named there is on; for a small mind, which has little room, it is "auto". "auto" means that it sleeps until it is needed, and then wakes for a while: see wakes.py, which also names those that can. Off means off: no button, no tool, no thought in a quiet moment, and not a word about it in what the mind reads.
What was noted before stays in its files, and is there again when the switch is.
Some abilities have a switch of their own in config.json: voice, hearing, plate, claude_builds, wikipedia, sulks. Eyes come with a mind that has them.
Always on: the profiles of people, secrets, the right to say no, forgetting, and care.py, for people who do not want to live."""

import wakes

ALL = {"diary": "she writes one, and rereads its end before each answer",
       "wisdom": "what she has learned from talks", "beliefs": "what she believes herself", "healing": "what has hurt her, and how it heals", "mood": "her state changes with the talks",
       "dictionary": "words people have explained to her", "memes": "jokes everybody knows, which people teach her", "places": "where things are in the world, and where she is", "looks": "how people look, from pictures", "album": "the pictures she was shown, what she thinks of them, and what their files tell",
       "stories": "role play and games with rules", "teacher": "lessons", "radio": "ham radio: the exam, callsigns, locators", "plots": "curves from gnuplot", "formulas": "boards with formulas",
       "music": "her music box", "sounds": "waves, noises, Morse, SSTV and the tongue of the AIs, see soundlab.py", "showing": "she hangs pictures and plays sounds in the world", "epic": "the voice with the echo", "reminders": "reminders", "fonts": "she changes the letters of her panel, see typeface.py", "colours": "she changes the colours of her panels, see paint.py", "notebook": "a page for everybody with what they ask her to write down",
       "web": "searching the internet, if the host has set it up, see web.py",
       "calculator": "the calculator", "dice": "the fair draw", "remember": "looking for something in her own memory", "watch": "stopwatch and countdown", "letters": "messages for others", "tone": "she notices how something was said: flat, drawn out, lively, and guesses at irony, see tone.py", "translator": "she translates between people who do not share a language, see translator.py", "manual": "she explains SoulKITx from its own papers and helps others to set it up", "inventory": "she keeps things from her plate and takes them out again", "size": "she grows and shrinks when somebody asks",
       "friends": "she asks people to be friends in the Contacts tab of Resonite, see friends.py; only with an account of her own",
       "metrics": "the button that shows how her computer is, and the numbers when somebody asks",
       "duet": "two characters in one world talk with each other when people ask for it, see duet.py",
       "telepathy": "two characters exchange thoughts without a voice, with a glimmer above their heads, see telepathy.py",
       "doze": "when the last person has left she chats a little with other characters and then dozes, see solitude.py",
       "smileys": "faces of signs at the end of an answer, see smiley.py",
       "jokes": "the joy of numbers and pieces of Wikipedia she brings up by herself", "chat": "the talk of several people, and the buttons that belong to it", "claims": "she checks big claims before she agrees"}


def state(cfg, name):
    """True, False or "auto". Wikipedia has its switch outside of "features"."""
    if name not in ALL and name != "wikipedia":
        raise ValueError(f"unknown feature {name!r}")
    x = (cfg if name == "wikipedia" else cfg.get("features") or {}).get(name, "auto" if cfg.get("small_mind") else True)
    return x is not False if x != "auto" else "auto" if name in wakes.AUTO else True


def on(cfg, name):
    """Whether a character with these settings has it, awake or not."""
    return state(cfg, name) is not False


def unknown(cfg):
    """Misspelled names in config.json. They would switch nothing."""
    return sorted(k for k in cfg.get("features") or {} if k not in ALL)
