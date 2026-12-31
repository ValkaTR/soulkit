# Changes

## Not yet a version: on the way to 1.1

- Directions as a compass says them («25 m to your left, to the north»), exact coordinates when somebody asks, and where north is.
- A small compass for whoever asks for the way.
- «Google it»: a search on the internet, with a free Tavily key or your own SearXNG.
- An inventory: the character keeps things from its plate and takes them out again in any world.
- «Teleport 5 meters north», and all other points of the compass.
- The button «Update» for the engine on the board «Metrics», which keeps your own settings and characters.
- The README says what to say for each skill, and gives the launch options for Steam.

## 1.0 (2026-12-31)

The first public version.

- Шорох, a character who can be she or he, with a body and two voices, in Russian and English, in Resonite and in the terminal: talk, voice, hearing by button, eyes, album, diary, people, moods, wisdom, beliefs, healing, boundaries.
- Two ways into Resonite: a creature in your world under your account, or a user with an account and a computer of its own (`own_account/`).
- `./setup.sh` sets everything up: asks, downloads, puts the mods into Resonite, checks.
- McpLink comes ready to use, with an installer.
- Text, image, voice and hearing models are chosen from lists that fill themselves, and changed while the character is awake. Each can also be "none".
- The board «Метрики» shows how the computer is, and restarts or shuts down the engine, Resonite or the computer; the buttons have to be held for three seconds.
- `/he` and `/she` in the console change the character at once: voice, words and soul.
- The host can give the character a new name, by word or with `/name`; it asks first, and the old name can come back.
- After good night the character sleeps where it stands; press on it for three seconds to wake it, or double click for the power buttons.
- `tools/new_character.py` makes a character of your own from a copy of Шорох and checks what you, or an AI, have written.
- While you wait, the speech bubble counts the seconds and says what is being done.
- Games: Dungeons & Dragons (SRD 5.2.1), a cyberpunk game, role play.
- Skills: calculator, plots, formulas, holograms, maths lessons, reminders, amateur radio, places and teleporting, memes, Wikipedia.
- Two minds to choose from: Qwen3.8 27B in Ollama, or Qwen4 35B-A3B in llama.cpp. `tools/get_models.sh` downloads the first one, the voice and the ears, `tools/get_qwen4.sh` the second one.
