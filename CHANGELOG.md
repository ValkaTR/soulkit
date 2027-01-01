# Changes

## Not yet a version: on the way to 1.1

- `/shutdown` (`/выключить`) in the console: the same as `./stop.sh`. An older McpLink that still runs in Resonite is named in one line, without an error text.
- The sign above the head: DejaVu Sans Mono, twice as large, in two colours (`"tag_colors"` in `character.json`). Things a character wears, from `characters/<id>/worn/` (`outfit.py`).
- `./start.sh` sets up a user service if there is none (without systemd, or with `"as_service": false`, the character lives in the window as before). `./stop.sh` and «[выключить искина]» under F4 switch it off. Services are called `soulkitx_<folder>`; older ones are renamed at the next start, and `"autostart"` in the configuration is no longer needed. `./service_autostart_on.sh`, `./service_autostart_off.sh`: whether it wakes with the computer.
- The inventory also answers to «хранилище», «банк предметов», "storage", "item bank".
- The plate takes the outermost thing that can be grabbed, and nothing that is hidden inside it: a launcher was kept as the sound of its rocket. «Put it away» (`away` of the inventory) destroys a copy the character took out, and only such a copy.
- `./update.sh [look]`: the update from a terminal; a service is stopped for it and started again.
- Russian: a he who is a mouse says «мыш» (`manly.py`); what he writes of himself, and what the program tells him, has the endings of a he.
- A character that spoke of its own accord could begin with the label people's messages have («[Friday 2027-01-01 …]»): it is taken out everywhere now.
- The project has a new name, SoulKITx (before: SoulKIT), and a new address, github.com/ValkaTR/soulkitx; the old one leads there. Files, services and models whose names begin with `soulkit` keep them, so nothing breaks.
- `./show_context.sh [words] [--who ID] [--from NAME] [--now] [--raw]`: the whole context before an answer, put together by the code of a real talk on a copy of the files; with words also the thoughts, tools and answer (`--no-answer`: without).
- A service (systemd, of the user): `./start.sh service install | remove | start | stop | restart | on | off | log`, `/service` in the console, a question in `setup.sh`. `./start.sh` opens the console of the running service, or starts it.
- Tone of voice: a dull, slow, drawn out voice compared with the usual one of the same person, and praise in such a voice as a hint at irony. Switch: `"tone"` in `"features"`.
- In Contacts, «come to me» from somebody in the same world moves the character; from another world it is a visit. Voice messages it cannot open because Resonite still runs an older McpLink are answered with what to do.
- Directions as a compass says them («25 m to your left, to the north»), exact coordinates when somebody asks, and where north is.
- Gear for a character with an account of its own: things from `characters/<id>/gear/` are equipped in Resonite's own way, by word, with poses, forms and a grip the host can correct. Needs the McpLink that comes with this version.
- A small compass for whoever asks for the way.
- «Google it»: a search on the internet, with a free Tavily key or your own SearXNG.
- An inventory: the character keeps things from its plate and takes them out again in any world. They are files in `characters/<id>/myobjectbank/`, in nobody's Resonite account.
- «Teleport 5 meters north», and all other points of the compass.
- Updating the engine with a button on the board «Metrics», by word («update yourself»), or by itself. It keeps your own settings and characters, and brings a new McpLink into Resonite when there is one.
- Two branches of updates: «stable» takes finished versions only, «development» everything new. The board shows your version and the newest of both; the character mentions a new one once and says what it brings (`NEWS.md`).
- Restart, update and shut down the engine, and for a character with an account of its own Resonite and the computer too, by voice, by text, in the console and in Contacts. It asks first.
- Automatic updates, on or off by word, for SoulKITx and for the Resonite of a character with an account of its own.
- A character with an account of its own closes a world it was a guest in, fifteen minutes after leaving it (`"tidy_minutes"`). Needs the McpLink that comes with this version.
- The character explains from README, SETUP and the manual how to set up SoulKITx, one step at a time.
- The README says what to say for each skill, and gives the launch options for Steam.
- A character with an account of its own lives more by itself: it accepts friend requests (or asks the host, as you like), may send some of its own, talks with every friend in Contacts in writing and by voice message, and visits friends who invite it. Needs the McpLink that comes with this version.
- Called away from company, it asks first, says goodbye and only then goes.
- «Shut down the engine» no longer leaves such a character out of reach: it sleeps and can be woken from Contacts.
- Permissions: the host can let other people update, restart, wake or shut down the character, its Resonite and its computer, each by itself, by word, in Contacts or in the console (F4 › «Права»).
- A character with an account of its own can be sent to another open world to call somebody, and comes back with the answer. Needs the McpLink that comes with this version.
- A status for each character, the same five as in Resonite: sociable, online, away, busy, invisible. The host switches it by voice, in writing, in Contacts or with `/status` in the console. With an account of its own the character shows it in Resonite too. Needs the McpLink that comes with this version.
- Sociable characters start a talk by themselves now and then (`"chatter_minutes"`).
- Trips with several stops: teleport, wait, come back.
- Words in Chinese characters are caught before they are said, and the character can explain the slip.
- The voice reads dates and version numbers properly, in Russian and English.
- The plate no longer needs the model for sounds.
- In the console the names of those who talk stand in [brackets], and what the program tells in *asterisks*.
- The messenger goes and looks even if the list of the world does not show the person, and reports aloud when it is back; in Contacts only if the host has gone.
- A character with an account of its own decides itself whom it invites to its home. The host can forbid or allow it, for one person or everybody, by word or in F4 › «Права».
- Each person has a favourite language, Russian or English, noted by itself or on request, to be seen in F4 › «Люди».
- `trusted.json` is gone. A friend of the host is now a mark on the person's card: «Mila is my friend». An old file is taken over by itself.
- Under the host's own account a character never reads or answers Contacts and accepts no friend requests there.
- The compass is twice as big. The folder of the inventory is `myobjectbank`, in small letters; an old one is renamed by itself.
- Several orders in one message, done one after the other, even across a restart of the computer.
- «Go to sleep» by word; «Good night» is now on the board «Metrics» and has to be held for three seconds.
- The board shows the models for text, eyes, voice and hearing.
- Groups of people: the character sees who stands with whom and who stands alone (`/groups` in the console). A character that roams walks up to them when it has been quiet for a while, takes a free place in the ring, and waves; if it is «sociable», it says hi as well. People who are «Busy» in Resonite are left alone, as far as their status is visible (only friends show it); people who are away are sniffed at.
- Absent people are recognised by their movements and not by their status: in another world, headset off, asleep in the headset, not moved for a long time. A «sociable» character may make a quiet written joke about somebody asleep in VR. Needs the McpLink that comes with this version.
- Somebody who talks counts as present even without moving: the mod tells one loudness number for each person, nothing is recorded.
- The host sets the character up in words, aloud, in writing, in Contacts or in the console: the paw ("you are left-handed now", `/paw left`), he or she ("you are a girl now"), and every skill of F4 ("turn off the skill plots", `/skill plots off`, "what skills do you have?").
- «Update right now, without asking» updates at once when the host says it, and more ways of asking for updates are understood. When asked about versions, the character looks at GitHub anew instead of believing what it knew ten minutes ago.
- Fixed: half a sentence from a game could become somebody's name in the profile, and «(secret)» piled up at the end of notes. Old profiles heal when they are read.
- The character knows that it belongs to its host, who pays for it and controls it, who the developer is, and whether the host or a guest is speaking.
- Fixed: the public character walked without bending the knees.
- Walking: «come here». A character with an account of its own walks with its own legs, around walls and people; the body in the world of the host glides and moves its legs. Where there is no way it teleports. Needs the McpLink that comes with this version.
- Waving with the left or the right paw. `"hand"` in `character.json` (left, right, both), also in F4. When the character writes *waves*, it waves.
- Each photo taken with the camera remembers where the camera was and which way it looked, where the character stood, and where everybody else in the world was.
- Interpreter: «translate for us» and the character translates between two people, Russian and English by voice, other languages in writing, until «stop translating». Also `/translator` in the console.
- «Wave a paw» is understood in many more ways, and an answer that is nothing but *waves a paw* now moves the paw.
- The panel, the camera and shown pictures leave the world together with the character, also when its Resonite is restarted or crashes.
- A character that may roam really goes where it says in a talk that it is going, within half a minute.
- «Where were you?»: the character knows who asked it to stay, who carried it off, from where to where and when, and tells it. Kept for twelve hours in `logs/trail.json`; «forget me» clears it.
- Reminders: midnight and the New Year are reckoned by the program and not by the mind, «wrong, at midnight» moves the reminder just made, and the character never promises a reminder that was not written down. «Wish everyone a happy New Year» is said to everybody near.
- Asked to stay somewhere and carried off by somebody else, the character goes back to its post by itself.
- «Where is my friend?» also says when they float in the air, and how high.
- More words for the host: «go into the social status», «switch to free roam mode».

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
