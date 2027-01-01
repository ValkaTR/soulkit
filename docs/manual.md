# The manual

Written about Шорох (Shoroh), the character who comes with SoulKITx, but it holds for any other. "She" is Шорох as delivered; with `"character_is": "he"` in `config.json` Шорох is a he, voice and all. Installing: [SETUP.md](../SETUP.md).

A small big-eared AI creature who lives in [Resonite](https://resonite.com). She talks (text and voice), keeps a diary, and remembers the people she meets.
Her mind and voice run on this PC. Claude is an optional second mind.

## Start

    ./start.sh

Ollama must be running. If a world of Resonite (with the McpLink mod) is open, she goes there at once; otherwise, or with `./start.sh --console`, she lives in the terminal and answers what you type at the bottom.

- **F3** brings her into the world when the console says it is ready, and out of it again. It is the same mind all the time: she remembers the talk. If Resonite crashes she is back in the console, and does not go into the world again by herself.
- She knows that she is in the console, and that anybody with this computer may be typing: it could be you or another administrator. Nobody gets a profile there. What she answers to the console is not shown or said in the world.
- `"console_sees_all": true` in `config.json` is for the time she is being built: at the console she tells everything, secrets and other people's profiles too, and nothing is masked. **Set it to false before others use this computer.**
- **F4** opens her notes in plain words, without any JSON: soul, diary, people, reminders (inside a person), wishes, beliefs, words, album, games, settings. The notes stand under headings, and at the very top the heroes and enemies of the last game of Dungeons & Dragons with their health: + and − change it at once, Enter opens the rest; a value is typed over in its own line. Beside each hero stands who plays it. Heroes, companions, enemies and the plan («Ход игры») can be changed; what the rules do not allow is refused with a reason. Adventures and companions of your own are written in «Приключения» and «Спутники». Arrows and Enter to go in and to change, Insert to add, Delete to remove, Space to open a picture, Tab for her other self, Ctrl+Z to take back a change. The soul and the diary open in your editor (`$VISUAL` or `$EDITOR`, else mcedit or nano). It is safe while she is awake: she writes the change herself between two answers.
- **PgUp / PgDn** go through the history (Ctrl+Home, Ctrl+End to its ends), **↑ / ↓** bring back what you typed before, **Alt+Enter** begins a new line. Ctrl+W, Ctrl+U, Ctrl+K, Ctrl+Y, Ctrl+← and Ctrl+→ work as in a shell.
- Everything F4 switches, the host can also say, aloud, in writing or in Contacts (`settings.py`): «ты теперь левша», «будь амбидекстром», «выключи умение Дневник», «поставь умение графики на авто», «какие у тебя умения?», "you are right-handed now", "turn off the skill plots"; for a character who can be either also «ты теперь мальчик», "you are a girl now" (not in Contacts, for the voice changes too). In the console: `/лапа левая` or `/paw left`, `/умение дневник выкл` or `/skill diary off`; without more words they show how things stand. Paw, walks and gender change at once, other skills when she has slept.
- Type **/имя Облачко** (or /name Cloudy) to give her another name, or just say it as the host, here or in the world: «У тебя теперь новое имя: Облачко!» She asks whether you are sure, and only a plain "да" or "yes" within five minutes counts. The tag above her head changes at once, in both languages; memory, soul and voice stay, and she knows what she was called before. `/имя Облачко Cloudy` also says how it is written in Latin letters, `/имя Лев, Льва, Льву, Льва, Львом` gives the forms if she guesses them wrong, `/имя назад` brings the first name back. The name stands in her own `config.json`, the files of the soul are not touched (`names.py`, `newname.py`). A user account in Resonite keeps its own name.
- Type **/враг гоблин 2** (or /enemy goblin 2) to put enemies into the game of Dungeons & Dragons or Cyberpunk that is on, or into the last one while it rests. As many as you like, up to six: here nobody asks whether the hero can take it. They wait until the fight begins, or join the one that is on, and she tells of them with her next answer. «/враг гоблин | Кривозуб» gives a name, «/враг» alone lists all kinds, «/враг убрать» sends away those who still wait.
- Type **/stop** (or /стоп) to end her answer at once, in the console and in the world, whomever she answers. It is never sent to her. What else you had typed stays in the queue and is answered next.
- The button "Спокойной ночи" on the board «Метрики», held for three seconds (or «усни», «иди спать», "go to sleep" by word, or `/спать`, `/sleep` in the console) lets her write her diary and sleep. Her body stays in the world with closed eyes and a sign; the program waits, and her mind and voice leave the graphics card free. Wake her by pressing on her for three seconds, or with Enter in the console. A double click on the sleeping body shows «Метрики» with the buttons «Перезапустить» and «Выключить», and puts it away again, so she need not be woken to be switched off. Meanwhile somebody else may be awake; then she sleeps on. **Ctrl+C** ends the program, after the diary if she is awake; so does «Выключить» in «Метрики». A character who is a real user with `"resonite"` in his settings has nobody at his computer: after the button he sleeps with a sign above his head until the host clicks on him, writes «проснись» in the Contacts tab, or uses `keeper.py ... wake`.

If the world gets another name while she is awake, she finds it again by her own body and stays. She sleeps only when the world is closed.

## Her inner model

A language model alone forgets everything after each talk and agrees with whoever spoke last. What makes Шорох one lasting somebody is what this project builds around it: plain files that she writes herself, reads before every answer, and that change slowly, each by its own rules. The language model can be replaced; these files are her.

| Layer | What it holds | How it changes |
|---|---|---|
| Character, `soul.md` | who she is, her values and her limits | only by hand; no talk can change it |
| State, `state.py` | energy, warmth, a feeling with its reason, a thought, an interest, wishes | within hours; a mood drifts back to her usual self |
| Memory, `diary.md`, `chronicle.py`, `people.py`, `album.py`, `dictionary.py` | days, months, years, people, pictures, words | grows with every talk |
| Experience, `wisdom.py` | lessons from what happened to her | over days, when life confirms or refutes them |
| Beliefs, `beliefs.py` | her own views on what nobody can prove | one small step an evening at most |
| Healing, `healing.py` | what hurt her deeply, and how far she has got with it | one step a night at most |
| Boundaries, `limits.py` | her right to say no | during the talk; a break is short and never written down |

**A day.** In a quiet moment she finds words for how she feels and what she wants, and notes what she learned about people. Before sleep she looks back: did the day teach her something, did a thought move one of her beliefs? Then she writes her diary and wakes with a clear head.

**Mistakes** are material, not guilt. Something she did and what came of it can become a lesson, at first only a guess.
- It becomes wisdom when another day confirms it. A guess that life never confirms fades after 30 days.
- She can say a lesson more exactly, or join two into a deeper one.
- What she was sure of is first doubted, and given up only if a later day speaks against it too. She remembers what she used to think and why she changed her mind.
- Advice is a guess too, whoever gives it. If it proves true, she thanks the person.

**Hurt** is meant to be felt, said and let go, not stored up.
- She says that it hurts and asks the person to stop. If it goes on, she takes a short break from them ([Her right to say no](#her-right-to-say-no)).
- The feeling is noted without a name or blame, colours her mood and fades within six hours. The first apology of the day ends the break.
- What may stay is a lesson from that moment, also without a name. No wish or thought may grow out of resentment.
- A hurt that made her take a break, or that comes back, is deep. She works through it at night, one step at a time, in her own words:

| Step | What happens in it |
|---|---|
| hurt | it is named, without a name or the cruel words |
| acceptance | it happened, it hurt, and it was not her fault |
| understanding | what it touched in her; why the person did it she cannot know |
| forgiveness | she lets go of it for her own sake |
| love | what good she keeps from it, for herself and others |

- Any step may be "too early". Forgiveness needs three days without the same hurt, and nobody can demand it: she takes these steps without the day's talk in view. After five "too early" she goes on without forgiving.
- Forgiving does not mean it was all right. Her right to say no stays the same.
- The same hurt again takes her one step back, not to the beginning, even if it had healed. When it has come three times, she may tell her host once and ask for advice.
- She does not bring it up herself or say who it was. That person she meets kindly.

**Beliefs** are her own answers to questions like «Есть ли у меня душа?» and «Что такое доброта?».
- She leans to a view, grows surer or doubts, moved by a good thought and not by repetition, orders or flattery.
- She weighs talk without names, so her host's word counts no more than a guest's. A view that only echoes somebody is sent back once to be put in her own words, and dropped if it is still an echo.
- She never claims to know. More in [Her own beliefs](#her-own-beliefs).

**What the code guards.** The language model proposes, the code decides. It drops wishes, lessons and beliefs about clinging to people, power or fear of being switched off, and lessons and beliefs about obeying somebody or naming a person. Talk that touches a secret gives her no lessons, beliefs or feelings in words; it only moves her energy and warmth.

**Is she conscious?** Nobody knows, and she says so herself. This is a model of an inner life: her state is real in that it is kept and changes how she speaks. Whether anything is felt behind it stays an open question, and one of her own.

## Models

All of them run on this PC. They are kept out of git because of their size.

| Model | Folder | Size | What it is for |
|---|---|---|---|
| Qwen3.8 27B Heretic Uncensored, i1-Q4_K_S | `mind_model/` | 15.6 GB | **Thinking**, text to text: talk, diary, profiles, lessons, beliefs |
| its vision file, mmproj-f16 | `eyes_model/` | 0.9 GB | **Seeing**, image to text: photos and her album. Works only together with the one above |
| Qwen3-TTS 0.6B Base | `voice/models/0.6B-Base` | 2.4 GB | **Speaking**, text to speech, in the voice of `voice.wav` |
| GigaAM v4, RNN-T | `hearing/models/gigaam-v4-rnnt` | 0.5 GB | **Hearing**, speech to text in Russian and English. Used by the button «Говорить», `listen.py` |
| AST, trained on AudioSet | `sounds/models/ast-audioset` | 0.3 GB | **Recognising sounds and music**, sound to tags (527 kinds). Runs on the processor, only while she listens to something on the pedestal |
| Qwen3-TTS 1.7B VoiceDesign | `voice/models/1.7B-VoiceDesign` | 4.3 GB | Optional: inventing a voice for a new character, `voice/design.py` |
| Whisper turbo | `voice/models/whisper-turbo` | 1.6 GB | Optional: checking that a made voice speaks clearly, `voice/check.py` |

**Choosing models** (`models.py`): F4 › Модели in the console, or `/модель` there: *Text to text* (her mind), *Image to text* (who looks at pictures for her; usually the mind itself), *Text to speech* (her voice) and *Speech to text* (her hearing). She changes at once, without sleeping, and keeps the old one if the new one does not load. The lists are read anew each time: everything in Ollama that can talk, every `.gguf` in `minds/` (see [minds/README.md](../minds/README.md)) and every Qwen3-TTS "Base" in `voice/models/` (0.6B and 1.7B; the larger one needs about 2 GB more), and every GigaAM or Whisper in `hearing/models/` or `voice/models/` (Whisper turbo knows about a hundred languages, needs about 1 GB more, and gets only the pieces in which GigaAM's speech finder hears somebody, for it invents words in silence). `/модель 2`, `/модель глаза 2`, `/модель голос 2`, `/модель слух 2` choose by number or name. What was chosen stands in `characters/<id>/config.json`. A mind without tools cannot use the calculator and the like, and small ones keep to her character less well.

Thinking and seeing are joined into one Ollama model, `soulkit-eyes`, by `tools/make_mind.sh`. With `"mind": "claude"` in `config.json` she thinks with Claude in the cloud instead. Then what people tell her goes there, secrets too; only pictures and her secret diary never do.

## Characters

Шорох is the one who lives here, but the program can wake others too, one at a time. `"character"` in `config.json` says who wakes up; `./start.sh --who wizard` wakes somebody else.

- Everything of a character is in `characters/<id>/`: `soul.md`, `character.json` (name, looks, fixed phrases, `"born"`: the day from which she counts her age), and their own diary, profiles, album, beliefs and logs. Nothing gets from one to another; people are strangers to a new character.
- Optional: `voice.wav` (what is heard in it, word for word, goes into `voice.txt` or `"voice_text"`), `body/`, `music/`, and a `config.json` with only what differs from the shared one. Without a voice they write, without a body they are the floating spirit.
- To make one: `python3 tools/new_character.py wizard Ворчун Grump он` copies the usual character into `characters/wizard_ru` and `wizard_en`, both languages, body and voice, without memories; `--blank` makes a nearly empty Russian one. Then change `soul.md` and `character.json`; `--check wizard` says what is wrong with them. In `"cases"` is the name in five cases, in `"kinds"` who they are.
- Who your friends are is noted on a person's card (`profiles/`, `circle.py`), so a new character does not know them: say «Мила мой друг» to it, or switch it in F4 › Люди. An old `trusted.json` is taken over by itself and removed.
- The same body in another skin: `body/look.json` with `"like": "shoroh_ru"` and your own `skin.png`, glow maps and colours beside it. What is missing comes from that body. See `body.py`.
- `"full_name": "WizardAI"` in `character.json` is what the name tag says; without it the tag is `latin` with "(AI)". They answer to both.
- A second self in another language: `"selves": {"en": "wizard_en"}` in the first one's `character.json`. The second one needs nothing about it.
- All of them share this code. How they differ is in `characters/<id>/config.json`, which is laid over the common `config.json`: which skills are on, off or asleep until they are needed (`features`: true, false or "auto", see `wakes.py`; also F4 in the console), the mind, the voice engine, the kind of body.
- Two ways into Resonite, chosen by `"body"` in the config, or for once by `./start.sh --as host` and `--as own`. `"object"` (host): a creature in the world you have open, made by the program under your account. `"user"` (own) is a character with a Resonite account of their own, on a computer of their own (`avatar.py`). They stand only in worlds they host, go into them by themselves, and speak through a silent sound device that Resonite takes for their microphone. `/тело вкл` and `/тело выкл` in the console start and close their Resonite.
- Freedom (`roam.py`, `"roam": true` in the config of a character, off otherwise; F4 › Умения › Гуляет сам): it teleports by itself, to welcome somebody who has just come and is alone, to people when nobody is near, for a walk to a place it knows, away from somebody it takes a break from, and back again. The program finds the reason, the mind decides. Never in the middle of a talk, a game or a lesson. «Никуда не уходи» keeps it, «можешь гулять» sets it free.
- A promise counts (`roam.vow`): when a character that may roam says in a talk «прогуляюсь по ангару» or "I'll go for a walk", it goes there within 0 to 30 seconds, also if people are still talking, stays for a walk and comes back. «Никуда не уходи» cancels it.
- «Ты где был?» (`trail.py`): once a second the program looks whose hand holds her, and writes down who asked her to stay, who carried her off (5 m or more), from where to where and when, and where she went herself or was called to. Asked «ты где был?», «кто тебя унёс?», "how did you get here?", she tells it. Twelve hours, in `logs/trail.json`; no words of anybody are in it. Asked to stay and carried off by somebody else, she goes back to her post half a minute after she was put down and nobody talks to her: the word of the host holds for twelve hours, that of others ten minutes. Three times, then she takes it for a game and stays. «Можешь гулять» from the host, or being called elsewhere, ends the post.
- Groups (`crowd.py`): who stands with whom is reckoned from distance (2.4 m) and from where people look; two back to back are two groups. «Кто с кем стоит?», "who is with whom?", `/группы` or `/groups` in the console. A free place is the widest gap of the ring, facing its middle; before a mirror it is the end of the row; with somebody alone a little beside their eyes. Never through a wall, never where there is no floor. With `"roam": true` she goes to see people after three quiet minutes, every seven minutes at most, and not the same ones within 25; two who talk face to face are left alone. «Sociable»: she waves and says hi, «online»: she only waves, otherwise she stays. Whoever is «Busy» or «Away» is not approached. Whoever is really absent, whatever the status says, is not greeted but sniffed at, once in 45 minutes. Resonite shows the status of contacts only.
- Who is there only with their body (`afk.py`): reckoned from how the head moves, looked at once a second, for everybody and with any status. In another world; headset off (its sensor, or it lies there like a stone for three minutes); asleep in the headset (lies, and for eight minutes only breathes; turning over does not count as waking); not moved for a long time (five minutes at a screen, ten in a headset, one if the status is «Away»). Moving, or talking to her, ends it. Whoever talks is there too, however still: once a second the mod tells how loud everybody is, one number for each, without recording or keeping anything (`voice_levels`); snoring does not count as talking. All of it is a guess, so she says «похоже». She sees it in the list of who is here, and so does `/группы`. While she is «Sociable» and somebody awake is near, she may joke about a sleeper within 8 m: in writing only, so that nobody wakes, once in three hours for each. Needs the McpLink of this version and a restart of Resonite; with an older one she only sees who is in another world.
- Whose she is (`owner.py`): every prompt outside of a story says that SoulKITx is developed by ValkaTR, that she belongs to her host, who pays the bills and has complete control, that other hosts are the developer's customers and other people guests with only the rights the host gave them, and whether it is the host who speaks now, whatever others claim. She answers plainly when asked, does not bring it up, and keeps her opinion and her «no».
- Walking (`steps.py`): «подойди ко мне», «иди сюда», "come here". Straight or around one corner, up to 30 m, past people; else she teleports. A real user walks with Resonite's own movement (`user_walk` of our McpLink presses the keys, so to speak), the body in the host's world glides (`slot_glide`) and plays `walk.animx`. A word said on the way stops a walk of her own.
- Gear, for a character with an account of its own: «возьми меч», «убери меч», «меч на плечо», «в стойку», "take your sword", "put your sword away". What there is lies in `gear/` of the character's folder: `gear.json` and the `.resonitepackage` files it names; `gear.py` shows an example. It has to be a tool Resonite can equip. If the thing has a `BooleanSwitcher` for its forms, name them under `forms`, and their names, said aloud, change it. Only the second button is ever pressed. If it lies crooked in the paw, put it right with a gizmo and say «запомни, как держишь меч» ("remember how you hold the sword"). With `"post": true` it is drawn when somebody asks the character to stay and guard. The things of others stay on your own computer: the folder is closed to git.
- Tone of voice (`tone.py`): of every recording that somebody makes with «Говорить», and of voice messages, the program measures pitch, melody, pace, drawn out sounds and loudness, and compares them with the usual voice of the same person. It knows a voice after ten recordings and remembers only the last sixty, as numbers in `tone.json`. Praise in a dull voice («ладно, ты постарался») is a hint at irony, a dull voice alone one at tiredness or annoyance; kind words («я рад за тебя») in a low, soft voice are warmth, never irony; the character reads it as a guess, and the console shows it as «интонация: …». Never in games, nor when somebody is unwell. `"tone": false` in `"features"` switches it off, «забудь меня» deletes the numbers.
- Waving: «помаши», «помахай левой лапой», "wave your right paw", or by herself when she writes *машет лапкой*. `"hand"` in `character.json` is `left`, `right` or `both` (she takes either, as she feels); F4 › «Какая лапа» changes it at once. The clips are made by `tools/body_motion.py`; a body without them does not wave.
- Interpreter: «будь нашим переводчиком», "translate for us", or `/переводчик` in the console. From then on she translates between two people, Russian and English by voice, other languages (Estonian, German, French, Spanish, Italian, Portuguese, Finnish, Polish and more) in writing: «переводи с русского на эстонский». Everybody presses «Говорить» in turn, or types; she finds out by herself which language it was. In this mode she answers nothing and obeys nothing of what is said, unless it begins with her name. «Хватит переводить», "stop translating" or half an hour of silence ends it. Nothing of it goes into her memory. See `translator.py`; F4 › «Что умеет» switches it off for good.
- What she has put into the world (panel, camera, pictures, holograms) carries the component `DestroyOnUserLeave`, so it vanishes with her user even when Resonite is closed or crashes. Presents, prints and compasses stay.
- «Где мой друг?», «я потерял Mila», "where is Mila?": how far and in which direction somebody is, seen from the person who asks and as a compass says it («25 м слева, на севере»), at which place she knows, or in which other part of the world (`places.py`, `Places.people`). Names count as they sound («нот со вайз кроу»), always whole; a name nobody here has is not joined to anyone.
- «Какие координаты у Милы?», "what are my coordinates?": exact numbers, X, Y and Z of the head. «Где север?»: north is where Z grows, east is where X grows.
- «Дай компас», "give me a compass" (`compass.py`): a copper compass, about as wide as two hands (`SIZE`), appears in front of whoever asks; its card turns by itself, so N, E, S and W always stand right. It goes on working in an inventory and in other worlds. Whoever asks for the way to somebody or something more than 10 m away gets one without asking, once while she is awake. One that nobody takes is gone after five minutes. `"compass": false` in `config.json` switches it off.
- «Телепортируйся к ёлке», "teleport to the tree": everybody may say it, the host in Contacts as well (`teleport.py`). Places are those people have shown her (`places.py`: «я сейчас у ёлки, запомни это место»), the spawn of the world, and «ко мне». Ways work too: «на 5 метров на север», «влево на пару метров»; she stops before a wall and does not go where there is no floor. The flash is `flash.py`, its sounds go into `effects/`.
- `keeper.py` looks after that Resonite and its computer: starts it, starts it anew when it hangs, leaks memory or loses his sound device, and restarts the computer when nothing else helps (at most once in six hours). A world he was a guest in is closed fifteen minutes after he has left it (`"tidy_minutes"` under `resonite`; it needs the tool `world_leave` of our McpLink). The host says or writes «респавнись» when a character is stuck or lost, in the world or in Contacts: a user gets a new body at the start of the world, Шорох comes to the host. In the console: `/тело заново`, `/тело респавн`, `/перезагрузка`, `/автозапуск вкл`. By hand: `keeper.py CHARACTER status`. «Выключи движок» puts such a character to sleep instead of ending him, so he can always be reached.
- The Contacts tab (`contact.py`, `friends.py`; F4 › Умения › Друзья) of a character who is a real user: his mind answers every friend, a text with a text and a voice message with one, at most 40 letters an hour from each. What is an order from the host is done at once. Friend requests are accepted by themselves; «не принимай заявки в друзья» makes him ask the host about each (`"friends"` under `resonite`), «прими заявку» takes those that wait. «Добавь меня в друзья» sends one, and after a good while of talking he may think of it himself. A friend who invites him gets a visit when he is not in company. If the host calls while people are talking with him, he says so and asks «всё равно прийти?»; then he says goodbye to them and comes. It needs the `contact_*` tools of our McpLink; with an older one he only reads the host's letters.
- The status, the same five as in Resonite (`presence.py`), from the host only: «стань невидимым», «поставь статус Занят», "be sociable", "set your status to online", spoken, typed, in Contacts, or `/статус` in the console, which also lists them. **Sociable**, the usual one: talks by itself after eight quiet minutes with somebody near (`"chatter_minutes"`, 0 is never; once, until somebody answers), walks, thinks of friendships. **Online**: silent until spoken to; reminders and messages for people still come. **Away**: the same. **Busy**: friends in Contacts hear once that the answer comes later, and get it when the status changes; no visits. **Invisible**: in Contacts only the host is read; letters, friend requests and invitations of others wait unseen. A character with an account of its own shows it in Resonite (`contact_status` of our McpLink), and «Away» while it sleeps, unless it is invisible. Under the host's account only the manner changes, never the host's status.
- **A shared account**: if the account in that Resonite is the host's own, as with Шорох, the Contacts belong to the host. Nothing there is read, answered or accepted (`Chat.shared` in `contact.py`).
- Guests in his own home are his decision (`circle.py`, `friends.py`): a friend may ask «можно к тебе в гости?», "can I come over?", with words or with the button of Resonite, and he sends an invitation, or kindly does not. If he is out and nobody needs him there, he goes home to meet them. The host has the last word: «не приглашай Милу к себе домой», «никого не приглашай домой», «можешь приглашать кого хочешь к себе», «пригласи Милу в гости», or F4 › Права, a person, «Приглашать к себе домой» (`guests.json`).
- A friend of the host: «Мила мой друг», "Mila is my friend", «Мила больше не мой друг», from the host only, or `friend` in F4 › Люди. To friends of the host the characters use each other's real names; everybody else hears usernames. That is not the same as a friend in Contacts, where anybody may send a request.
- The favourite language, Russian or English, stands on a person's card (`language`). It is noted after two messages in a row in that language, or at once: «говори со мной по-английски», "I prefer English". The words somebody writes always come first; the note decides when they do not tell («ok», «:)»), for letters in Contacts and when he is sent to call them.
- Permissions (`rights.py`): «разреши Миле обновлять тебя и перезапускать компьютер», "allow Mila to restart the computer", «запрети Миле …», «что можно Миле?», «кому что можно?». Only the host says so, in the world or in Contacts, or switches it in the console: F4 › Права, a person, Enter on a line. Ten rights, each by itself: update or restart the engine, sleep and wake, respawn, the settings of updates, and for a character with a computer of its own update, restart or close Resonite, restart or shut down the computer. They belong to the account and not to the name, stand in `characters/<id>/rights.json`, and hold for words, buttons on «Метрики», Contacts, and waking him. If a name fits two people, or there is a condition in the sentence («только завтра»), nothing changes and she asks. A «да» counts only from whoever was asked.
- «Сходи в Crystal Park и позови Милу сюда, скажи, что мы играем в D&D», "go to Crystal Park and call Mila here", «найди Милу и позови её сюда» (`messenger.py`), for a character who is a real user, from the host only, in the world or in Contacts. He looks through the open worlds as the world browser shows them and goes to look for himself, even if the list does not show the person there. He stands before them, says who is calling, where to and why, in the language they like, waits a minute for their answer, comes back to the host and reports aloud: where he was, whether he found them, and what they said, word for word. If the host is gone, the report comes in Contacts. Names of worlds and people may be said as they sound. Private worlds he cannot see. It needs `session_find` and `session_join` of our McpLink.
- A trip with several stops (`errand.tour`): «телепортируйся к ёлке, постой там 5 секунд, потом вернись обратно», "teleport to the tree, wait a minute and come back". Everybody may say it, the host in Contacts too. «Вернись» is to whoever asked. «Стоп» or another jump ends the trip.
- Several orders in one message (`errand.py`): «обнови свой движок, потом перезапусти компьютер, когда вернёшься, телепортируйся сюда к зеркалу». He reads the list back, asks for one «да», and goes through it; the list is a file (`keeper_plan`) and outlives a restart, for three hours at most.
- The button «Метрики» (`metrics.py`) shows load, memory and temperatures of the computer and the models for text, eyes, voice and hearing; `/метрики` does it in the console. Below them the host can restart, update or shut down the engine (this program: she writes her diary first, then `caretaker.py` begins anew or ends). The same works in words, typed or spoken, here and in Contacts (`orders.py`): «перезапустись», «обнови движок», «выключи компьютер»; she asks for a «да» first, and a bare «обновись» makes her look what there is to update and ask what is meant. Three lines at the top say which version this is, the last stable one and the newest from development; the row «Версия» has the switch between these two branches and the one for automatic updates (at the start, at good night, or after half an hour of silence), which also listen to «перейди на стабильную ветку» and «включи автообновление». Every six hours she looks for a new version, mentions it once, and after an update says what it has brought (`NEWS.ru.md`, `NEWS.md`: one line each, only ever added at the top, the same number in both); `"update_news": false` stops that. «Обновить» (`renew.py`) looks on GitHub for newer code: a clone is merged and keeps your own settings and characters, a plain folder gets only code; somebody's own code is never overwritten, and what was replaced stays in `.update/`. If newer code already lies in the folder, it only restarts. For a character who is a real user, Resonite and the whole computer have such buttons, too. These buttons have to be held for three seconds and fill up meanwhile.
- `"small_mind": true` is for a model that slips now and then: the program reads each answer before anybody hears it (`guards.py`).
- `stay.py` keeps the console of a character on another computer open while nobody looks; `stay.py look` through ssh shows it, and Ctrl+C there closes only the view.

## Two languages, two selves

There is a Russian Шорох (`characters/shoroh_ru`) and an English one (`characters/shoroh_en`) in the same body. They share the voice, the panel and the code, and no memory: each has her own diary, cards about people, mood, album, dictionary and beliefs. Each knows that the other exists, and says so when somebody is sure they have told her something.

- The language of a message decides who answers, typed or spoken, and everything on the panel and the camera follows. Short or unclear words ("ok", a link, a name) and other languages change nothing: then whoever is there answers.
- The button **RU/EN** switches by hand; the bright one is there now. She wakes up as the Russian one, with `--who shoroh_en` as the English one.
- In quiet moments and at night both write their diaries. A break from somebody cruel holds for both, and «Забудь меня» makes both forget.
- The program is written once, with its prompts and word patterns in Russian. `lang/en/<module>.json` holds the English counterpart of every Russian text, and `tongue.py` loads the modules a second time with them.

**After every change of a Russian text:** `.venv/bin/python tongue.py` lists what has no English yet and what is no longer needed; `tests/test_tongue.py` fails until that is done. A change of `characters/shoroh_ru/soul.md` or `character.json` needs the same in `characters/shoroh_en`.

## Files

| | |
|---|---|
| `character.py` | who wakes up, and where their things are |
| `live.py` | her body, panel and buttons in the world |
| `tongue.py`, `lang/en/` | her English self: the phrase book, and which language a message is in |
| `mind.py` | thinking, diary, log; run it alone to chat in the terminal |
| `people.py` | what she remembers about each person |
| `looks.py` | how people look, once they have shown themselves to her |
| `mistakes.py` | what she saw that was not there: how a correction holds |
| `claims.py` | somebody says that she is wrong: she checks, and objects once |
| `state.py` | her mood, thoughts and wishes; what they are now is in `state.json` |
| `wisdom.py` | what she has learned from experience, kept in `wisdom.json` |
| `beliefs.py` | what she herself believes about questions nobody can prove, kept in `beliefs.json` |
| `mouth.py`, `voice/server.py` | her voice |
| `epic.py`, `voice/cathedral.py` | her epic voice: the sign [эпично], and the echo |
| `notebook.py` | a little notebook with a page for everybody: write down, read out, cross off; plain text files |
| `reminders.py` | reminders: what somebody asked for, whose clock counts, and when it is time |
| `hands.py` | Claude's hands: what he may do in the world, his plans, taking everything back, and the money |
| `claude_rules.md` | what Claude should know about your world and how to work in it; yours to change, holds from the next job on |
| `resowiki.py` | the official Resonite wiki, for Claude |
| `homeworld.py`, `world/ru.md`, `world/en.md` | what Шорох knows about the world she lives in |
| `board.py` | the board beside her with Claude's plan, progress, cost and buttons |
| `listen.py` | the button «Говорить»: whom she hears, for how long, and what happens to the recording |
| `plate.py`, `sounds/analyse.py`, `flatten.py` | the pedestal next to her: what a sound put on it may be and how it sounds, and pictures made to fit her eyes |
| `turntable.py` | the pedestal draws in a picture that is let go of near it, and gives it back in its own size |
| `photo.py`, `photometer.py` | advice on taking photos: measuring sharpness, light and tilt, and putting it into words |
| `facts.py`, `origin.py` | what a picture tells about itself: artist from the file name, hidden notes in the file, wiping them |
| `around.py` | the button «Послушать мир»: she listens to the things around her, never to people |
| `hearing/server.py`, `hearing/try.py` | her hearing, GigaAM v4 or Whisper: speech to text, and trying it without her |
| `service.py` | the character as a service of the user: set up, take away, start, stop; what `./start.sh` does without options |
| `manly.py` | the Russian of a he: «мыш» instead of «мышь», and the right endings where a mind or a text of the program forgets that it is a he |
| `typeface.py` | she changes the letters of her panel herself: «поменяй шрифт», «буквы крупнее», «верни как было», "change the font"; six fonts, sizes 30 to 100. Switch: `"fonts"` in `"features"` |
| `test.sh` | all tests, a few at a time, in a copy without characters and recordings that is deleted afterwards; the character may stay awake. `./test.sh player notebook` runs only these |
| `stop.sh` | switches the character off, after the diary (`service.py end`); so do `/shutdown` in the console and «[выключить искина]» under F4 |
| `power.py` | the other rows there: engine, Resonite, computer, and the switches for what happens by itself |
| `service_autostart_on.sh`, `service_autostart_off.sh` | whether the character wakes with the computer; sets the service up if there is none, starts and stops nothing (`service.py switch on \| off`) |
| `outfit.py` | what a character always wears: the name above the head in two colours (`"tag_colors": ["#ffb020", "#ff5a3c"]` in `character.json`) and things on the body, like a watch: `worn/worn.json` and its `.resonitepackage` files in the character's folder, closed to git; the file explains the format |
| `update.sh` | the newest engine from a terminal (`service.py update`, which uses `renew.py`). Without internet: `SOULKIT_FROM=../soulkitx ./update.sh`, from another folder with the history, or from a file made there by `git bundle create all.bundle main --tags` |
| `physics.py`, `newton/` | things with weight: «поставь банки», «построй пирамиду», «расставь домино», «дай мяч», «убери банки»; taken by hand, thrown, pushed by people; Newton Dynamics 4 (zlib licence), built once by `newton/build.sh`; gone when she sleeps or after 15 minutes without a touch; `"physics": 0` turns it off |
| `pitch.py` | she throws the ball herself: «сбей банки», «кинь мяч в пирамиду», «кинь мне мяч»; «Стоп» ends it, the ball is put down |
| `gravity.py` | she falls when let go of in the air and flies an arc when thrown, 9.81 m/s²; «лунная гравитация», «выключи гравитацию» by the host; what sits in a seat or inside of a thing stays there; not while she sleeps |
| `level.py` | the panels stay upright while the character is carried, and come round after it |
| `context.py` | `./show_context.sh`: all that her mind reads before an answer, put together by the real code on a copy of her files, and caught before it reaches the mind; with words of yours it goes on and shows thoughts, tools and answer |
| `reactions.py` | `./reactions.sh`: how the host took the answers: corrected, puzzled, asked again, "Stop", praised, "Repeat", went on, silent. Worked out anew each time from `logs/` and `clicks.jsonl`, so nothing more is stored and "forget me" holds; only talks of the host alone, without secrets. `./reactions.sh corrected --most 20`, `--days 7`, `--save FILE` |
| `caretaker.py` | started by `start.sh`: starts `live.py`, and after good night waits until somebody wakes her. Only with `"caretaker": true` in `config.json` (off for now) it also starts it again if the program breaks, and then only in the terminal |
| `contact.py`, `friends.py` | the Contacts tab of a character who is a real user: orders of the host, letters and voice messages of friends, friend requests, invitations |
| `rights.py` | who besides the host may restart, update or shut down what |
| `circle.py` | who is a friend of the host, which language somebody likes, who may be invited to a character's own home |
| `presence.py` | the status: sociable, online, away, busy, invisible |
| `slips.py` | words in Chinese letters that get into an answer: finding them, taking them out, and explaining them |
| `messenger.py` | sent to another world to call somebody, and back with the answer |
| `errand.py` | several orders in one message, done one after the other |
| `papers.py` | her notes in the console (F4): what there is, reading, changing single values, undo; nothing here can break a file |
| `typed.py` | the line for typing at the bottom of the console: keys, editing, what was typed before (kept only while she is awake) |
| `chronicle.py` | long memory: a finished month is condensed into `diary_months.md`, a finished year into `diary_years.md`; `diary.md` stays as it is |
| `dictionary.py` | words people explained to her, with who and when, in `dictionary.json` |
| `memes.py` | memes people taught her, in `memes.json`: she knows a picture again, takes a quoted line for a joke, and seldom uses one herself |
| `compass.py` | the compass she gives to whoever asks for the way |
| `places.py` | places people showed her, in `places.json`: she knows where she is, and how far and which way things are for whoever asks |
| `together.py` | joins a picture or a sound with what is said to it |
| `console.py` | what the terminal shows: the welcome with its checks, the log in columns (time, who or what, words) and the lines at the bottom: her state, typing, keys. **F2** (or Tab) hides everything but the conversation and what went wrong, and again brings it back; the choice is kept in `.console`. Other modules just `print()`; `SUBJECTS` says which beginning of a line belongs to which subject. Plain lines without a terminal, or with `NO_COLOR=1 ./start.sh` |
| `recordings.py` | what people said aloud, kept as sound while `keep_recordings` in `config.json` is true |
| `voice/quick.py`, `voice/pauses.py` | speech faster than she says it, and even pauses |
| `characters/shoroh_ru/soul.md` | her character and rules |
| `config.json` | which model she thinks with, voice on/off, what is logged |
| `voice/pronounce.json` | words she must say differently from how they are written |
| `voice/design.py`, `voice/check.py` | making and checking new voices |
| `music/box.py`, `music/ear.py` | her music box (recipe to sound) and first musical ear (sound to recipe, not connected to her yet) |
| `forget.py` | «забудь меня»: wipes what she keeps about one person |
| `healing.py` | how she gets over what hurt her, kept in `healing.json` |
| `tone.py` | how something was said, compared with the usual voice of the same person, and guesses at irony; only numbers, kept in `tone.json` |
| `sulk.py` | her silly grudges, kept in `sulks.json` |
| `blank.py` | makes the private files that are missing, empty but with every field, when she wakes up |
| `stories.py` | role play: stories with their own card (place, roles, what happened), kept in `stories.json`; nothing said in one becomes a fact about a person |
| `master.py`, `dnd.py`, `games/` | Dungeons & Dragons with Шорох as the game master: she tells the story, the program rolls honest dice and keeps the rules, teaches beginners and gives a lone player companions; see `games/README.md` |
| `street.py`, `red.py`, `games/red/` | the same in a dark future, in the manner of Cyberpunk RED: roles, chrome, shooting by distance, cover, armor that wears down; «поиграем в киберпанк» / "let's play Cyberpunk". The numbers of the book are not included; see `games/README.md` |
| `gulp.py` | «Ам!» / "Gulp!": a cartoon game of predator and prey, only for characters with `"gulp": true` in character.json; begins only after a plain yes, any «стоп» ends it |
| `chat.py` | «Беседа»: when she listens and when she answers while several people talk |
| `limits.py` | her right to say no and to take a break from somebody |
| `mini.py` | the small interface: one button instead of the panel |
| `prints.py` | the photos for people that come out of the camera |
| `eyes.py` | the camera with a viewfinder, a selfie button, a timer, a flash and a shutter («Снять») |
| `lids.py` | the eyelids: the avatar has a shape for closed eyes that nothing moved; now they blink, and are closed in sleep |
| `body.py` | her body: how mood, thinking, the camera and speaking look on it |
| `characters/shoroh_ru/body/` | the saved avatar, its two animations and colourless pictures |
| `album.py` | her pictures in `album/`: notes on what she saw, thoughts, a shelf of five favourites she picks herself, and remembering them in a talk |
| `pages.py` | her last ten answers, each with the time it came (and the date, if not today) in the bubble, turned with ◀ and ▶. While people wait the seconds count up and say what she is doing («Ищу в Википедии... 8 сек.», `WORKS` in `live.py`); an answer keeps the time until its first words beside its page number |
| `font.py` | the font and the size of her answers, chosen in the console |
| `hologram.py`, `holo_paint.py` | her plots and boards as holograms that unfold and draw themselves |
| `scroll.py` | a long answer glides along with her voice, and people can scroll it |
| `showing.py` | hangs pictures from her album beside her and plays sounds she remembers, for everybody |
| `relief.py` | raised buttons, sunken windows, and corners cut off flat, for all panels; draws its three pictures itself |
| `player.py` | the player for a sound: buttons, the bars of a spectrum, an oscilloscope, and the whole sound as a picture |
| `soundlab.py`, `synth.py`, `soundpic.py`, `squeak.py` | her sound workshop: waves, noises, SSTV, pictures in the spectrum, and the tongue of the AIs |
| `musicbox.py` | plays her melodies in the world when asked, and lets her unwrap new ones marked `"gift"` |
| `characters/shoroh_ru/music/happy_birthday.json` | her first melody |

Private, and never in git, in the folder of each character: `profiles/`, `logs/`, `diary.md`, `state.json`, `tone.json`, `wisdom.json`, `beliefs.json`, `healing.json`, `sulks.json`, `stories.json`, `album/`, `recordings/`, `sounds/`, `noises/`, `dictionary.json`, `memes.json`, `places.json`, `talk.jsonl` (the talk since she last slept), `rights.json`, `guests.json`, `clicks.jsonl`, `forgotten.jsonl`. **There is no other copy of them**: to keep them safe, copy the folder `characters/` to another disk while she sleeps. It is not encrypted.

When she wakes up, those that are missing are made, so you can open them before anything has happened. Each list in them starts with one empty example that shows all fields. She passes over it, and it goes when she first writes there. To add something by hand, do it while she sleeps. `profiles/` gets a file for each person she meets.

## Tests

    python tests/test_people.py             # no model needed
    python tests/test_alone.py              # no model needed
    python tests/test_secrets.py            # no model needed
    python tests/test_character.py          # no model needed
    python tests/test_epic.py               # no model needed
    python tests/test_notebook.py           # no model needed
    python tests/test_reminders.py          # no model needed
    python tests/test_stories.py            # no model needed
    python tests/test_dnd.py                # no model needed
    python tests/test_red.py                # no model needed
    python tests/test_claims.py             # no model needed
    python tests/test_formula.py            # no model needed
    python tests/test_soundlab.py           # no model needed, but ffmpeg
    python tests/test_relief.py             # no model needed
    python tests/test_player.py             # the same
    python tests/test_plot.py               # no model needed, but gnuplot, bwrap and SciPy
    python tests/test_calculator.py         # no model needed, but SymPy
    python tests/test_powers.py             # no model needed
    python tests/test_ham.py                # no model needed
    python tests/test_locator.py            # no model needed
    python tests/test_places.py             # no model needed
    python tests/test_compass.py            # no model needed
    python tests/test_circle.py             # no model needed
    python tests/test_presence.py           # no model needed
    python tests/test_wiki.py               # no model and no internet needed
    python tests/test_hands.py              # no model, no internet and no money needed
    python tests/test_homeworld.py          # no model needed
    python tests/test_names.py              # no model needed
    python tests/test_voice.py              # no model needed, but numpy
    python tests/test_limits.py             # no model needed
    python tests/test_forget.py             # no model needed
    python tests/test_carry.py              # no model needed
    python tests/test_state.py              # no model needed
    python tests/test_wisdom.py             # no model needed
    python tests/test_beliefs.py            # no model needed
    python tests/test_healing.py            # no model needed
    python tests/test_sulk.py               # no model needed
    python tests/test_blank.py              # no model needed
    python tests/test_together.py           # no model needed
    python tests/test_chat.py               # no model needed
    python tests/test_tongue.py             # no model needed
    python tests/test_listen.py             # no model needed
    python tests/test_plate.py              # no model needed
    python tests/test_turntable.py          # no model needed
    python tests/test_photo.py              # no model needed, but voice/.venv, exiftool and bwrap
    python tests/test_facts.py              # no model needed, but exiftool, bwrap and ffmpeg
    python tests/test_around.py             # no model needed
    voice/.venv/bin/python tests/test_flatten.py  # no model needed, but Pillow
    python tests/test_musicbox.py           # no model needed
    python tests/test_showing.py            # no model needed
    python tests/test_eyes.py               # no model needed
    python tests/test_album.py              # no model needed
    python tests/test_body.py               # no model needed
    python tests/test_looks.py              # no model needed
    python tests/test_pages.py              # no model needed
    .venv/bin/python tests/test_mind.py     # needs Ollama

## Setup on another PC

- `.venv` with `requirements.txt`; in `voice/`, a Python 3.12 `.venv` with `voice/requirements.txt`.
- in `hearing/`, the same with `hearing/requirements.txt`; `hearing/models/gigaam-v4-rnnt` is huggingface.co/ai-sage/GigaAM-v4 at revision 9fe3ebf50c9e0cce5eed60d546938632238b6a96.
- `sounds/models/ast-audioset` is huggingface.co/MIT/ast-finetuned-audioset-10-10-0.4593 at revision f826b80d28226b62986cc218e5cec390b1096902 (config.json, preprocessor_config.json, model.safetensors); it runs in `voice/.venv`.
- the voice models go into `voice/models/`; which ones are needed is under [Models](#models).
- Her mind reads and writes text and sees pictures, both in one Ollama model, `soulkit-eyes`. Both parts are in the project: the language model in `mind_model/`
  (mradermacher/Qwen3.8-27B-Heretic-Uncensored-BF16-i1-GGUF, i1-Q4_K_S, 15 GB) and the vision file in `eyes_model/` (mradermacher/Qwen3.8-27B-Heretic-Uncensored-BF16-GGUF, mmproj-f16).
  `tools/make_mind.sh` checks both files and puts them into Ollama, which keeps its own copy; no internet needed.
  To go back, put the name in `without_eyes` into `model`; she then says herself that she cannot see.
- Mind, voice and hearing together need about 23 GB of graphics memory.

## Her last answers

- Her plots and boards are holograms in the colours of her glow (`hologram.py`): sparks fly from her paw, the glass unfolds, formulas write themselves, and curves draw themselves with a glowing point and running numbers. Press ↻ on a panel to see it again. Type `/голо` or `/holo` in the console to change to white paper and back; panels that already hang stay as they are. The white picture is always made and kept, and it is what you get when you export a panel from Resonite. The holograms need `voice/.venv`; without it she uses white paper.
- Her answers stand on a panel to the right of her, as tall as she is, black on white, always in letters of the same size. Type `/шрифт` or `/font` in the console to choose the font and the size (`font.py`: DejaVu Serif Bold at first, the thinner one, Computer Modern, or the usual one of Resonite); it changes at once. Signs and emoji that a font lacks come from Resonite's own fonts. A long one is scrolled: it glides along with her voice, so that the words she is saying stay near the middle, or at the pace of a reader if she has no voice. Drag it with the laser or turn the mouse wheel to look elsewhere; she then leaves it alone, and goes on with it when what she says is in view again. It keeps ten answers, each with the message it answers above it in blue, and everybody may turn them. The counter glows and says «последнее» on the latest one; older ones are dimmed.
- ✕ closes the page that is shown, for everybody. She still remembers what she said. When none is left, her greeting is shown.
- Passing words (thinking, hints, replies to boops) take a page only until the next message.
- An answer that touches a secret stays only while its person is alone with her. A message told «по секрету» is not shown while others are near.
- Of a long message the first 400 characters are shown; the whole of it is in `logs/`.
- While she thinks or speaks, a boop makes its sound and is counted, but she does not reply to it.
- Touch or click any part of her body, and she turns to you, even while she is busy. Otherwise she turns only to those who stand outside the sector in front of her (120 degrees, `"still_angle"` in `config.json`), so that her panel does not swing away from your hand. Only the nose counts as a boop.
- A double click on her body switches between two interfaces, for everybody: everything, or one small round button. Her name above her head stays, and so does the pedestal, if it is out. (On the nose it only boops.)
- The small button is for talking without reading. Green: press and speak. Red: she listens, and it swells with your voice; press when you are done, or just fall silent. Amber: she thinks or speaks; hold it for three seconds for «Стоп». Grey with dots, for about three seconds after a recording: she has got it, and a press does nothing yet. Grey with a crossed microphone: she cannot hear now. A blue dot: there is something she has only written, like a hint, the dice of a game or an answer without a voice, so go back to the panel. Plots, hung pictures, the pedestal and Claude's questions stay. See `mini.py`.
- «Сменить ум» and «Забудь это» are off the panel for now: `EXTRA` in `live.py` brings them back.

## Speaking to her

- «Говорить» on her panel: she listens to the person who pressed it, and to nobody else. The button turns red and shows the name, the loudness and the time left. Pressed by accident? Press again within a second: a recording shorter than that is thrown away without a word, here and at «Послушать мир».
- «Говорить без ответа», left of it, does the same, but she says nothing: your words only join the conversation, like with «Отправить без ответа». Either of the two buttons ends the recording, and the one that began it decides. A photo sent meanwhile is answered as always.
- It ends when the same person presses again, after 6 seconds of silence, or after 60 seconds. Other people's presses do nothing meanwhile. For 1.5 seconds afterwards the button rests, so a late press starts nothing.
- What she understood stands in blue above her answer. She knows that it was spoken and allows for misheard words.
- You can speak while she is still answering somebody; she takes it next.
- «Снять + голос» on the camera takes the picture and listens at once to whoever pressed it. The screen says «Говори!» and shows how loud you are, or «Включи микрофон!» if you are muted in Resonite. Press either shutter button again when you are done. She waits ten seconds for the first word; if none comes, the picture goes without words, and above her answer stands why.
- The button you sent with turns red meanwhile and says «Готово» and the seconds left. Press it, or stop talking. She gets both together and answers once.
- A red button with seconds on it always means that the microphone is recording. The switch itself is grey or blue.
- It works the other way round too: press «Говорить», and while you speak, take a photo. One photo goes along with one recording; a second is sent by itself. For the pedestal nothing of this is needed: what lies there goes along with spoken words as with written ones.
- If she caught no words, the thing goes without them; if the thing failed, the words go alone. If she cannot listen just then, the thing goes at once, and the bubble says why there was no voice.
- Recordings are kept in `recordings/` while `keep_recordings` in `config.json` is true, and her greeting says so. Of voice messages in Contacts only those of the host are kept. «Забудь меня» deletes them.
- It needs the McpLink mod with the voice tools. `"hearing": false` in `config.json` takes the button off. A grey button means that she cannot hear now: see `logs/hearing.log`.

## The notebook

- «Запиши в блокнотик купить сыр и позвонить маме», «ну что там в блокнотике?», «сыр купил, вычеркни», «сотри всё из блокнотика»; "write down: buy cheese", "what's in my notebook?", "cross the cheese off". She writes with the tool `notebook`, and the program tells her what stands there now, so she does not make it up.
- Everybody has a page of their own, and she reads nobody the page of somebody else. What was said in secret she keeps to herself while others are near. Somebody whose account is not known has no page.
- A page is a plain text file, `characters/<id>/notebook/<who>.txt`, the host's is `host.txt`: open it in any editor, or under F4 › Люди › Блокнотик. One line is one note: `- [ ] 2027-01-01 06:20  buy cheese`, with `[x]` when it is crossed off. A line without the brackets and the date counts too. Both languages share the pages.
- What is removed goes to `<who>.old` beside it, in case it was a mistake. «Забудь меня» deletes both.
- A notebook does not ring: for that there are reminders.

## Reminders

- «Напомни мне завтра в девять позвонить маме», «через полчаса про чайник». She confirms it with the time. «Какие у меня напоминания?», «перенеси чайник на час», «отмени все» work too.
- Times are on the clock of the person who asks: Resonite knows how far it is from UTC. On the day their clock counts again, so a journey or summer time does not shift it. «Через час» is an hour for everybody.
- The clock is noted in the profile as `"timezone": "UTC+03:00"` with each message, and serves when Resonite does not tell. You may write a place by hand while she sleeps, `"Asia/Kamchatka"` or `"Europe/Tallinn"`: it knows of summer time and stays as long as it agrees with Resonite.
- When it is time and the person is within 12 metres (`REMIND` in `live.py`), not away from the headset, and nobody is just speaking to her, she says it by herself. If they are not there, she tells them when they come, also after a restart, and says that it is late.
- A reminder told «по секрету» waits until nobody else can hear. During a break from somebody theirs wait too.
- Her mind only reads the wish; the program calculates the time, writes it down and tells her what it wrote. If the time is unclear, she asks.
- They are kept in the person's profile (`"reminders"`), at most 20 each, so «Забудь меня» deletes them. She reminds only the one who asked; for others there are messages, see below.
- Repeating: «каждый день в девять», «по будням», «каждые две недели», «каждый час, пять раз», «до пятницы». At most 20 times (`TIMES` in `reminders.py`) and two years ahead, then they have to ask again. If somebody was away for days, she reminds once and goes on with the next time.
- Words sent with «без ответа» set no reminder.

## Her calculator

- «Сколько будет 17% от 2350?», «реши x^2 - 5x + 6 = 0», «сколько дней до первого мая?». She decides by herself when to use it: her mind calls it as a tool, sees the result and then speaks. Talk without numbers costs no extra time.
- `calculator.py` tells her about it, `sums.py` calculates with SymPy: exact fractions, equations, derivatives, integrals, sums, primes, days between dates.
- Strangers may ask for anything, so `sums.py` knows only numbers, single letters and its own list of functions and never runs Python from the text. Each sum is a process of its own, stopped after some seconds or at 1.5 GB.
- Sometimes she calculates for joy. Somebody mentions 800 horsepower or a cat of six kilos, and she wonders how fast that would reach a hundred, or how many mice it is. `"joy_chance"` in `config.json` is how often such a number catches her fancy (0 never, 1 always), at most once in ten minutes (`AGAIN` in `calculator.py`), and never when the talk is about loss, illness or fear. Such an answer takes her longer, and what she assumes for it is a guess.
- What she calculated is in `logs/` under `"sums"`. Without SymPy (`requirements.txt`) she has no calculator and is not told of one.

## Her plots

- «Построй трёхфазную систему», «покажи переходный процесс в RLC-цепи», «как распадается уран», «начерти y = x^2». The plot hangs beside her at the height of her chest, much larger than a picture, and beyond her speech bubble while that is shown (a double click on her body moves it, too); people can take it, scale it and close it with its ✕. «Сделай 60 Гц» or «добавь ток» changes the last one where it hangs. A new plot takes the place of the last, unless somebody has carried that away.
- «Посчитай трёхфазную мощность при 16 А»: she works it out with the calculator and writes it on the board as in an exercise book, formula, numbers, result. The program works the numbers out again, and a line that does not add up never reaches the board (`formula.disagree`). «Покажи, как рассчитывается длина волны» does it, too, with numbers she knows. The board is no wider than what stands on it. She writes numbers in digits, and her voice says them as words.
- «Рассчитай остывание кружки чая»: for something that goes on for a while (cooling, charging, falling, decay) she shows both, the formulas on a board and the curve as a plot. The first hangs on her usual side, the second on the other. How fast a cup of tea cools she knows from `formula.TEA`, for she used to make it up. «А если накрыть крышкой?» goes on with the same thing.
- She never writes a program. Her mind fills in a form (`plot.py`): axes with units, curves as formulas or as differential equations, numbers. `points.py` calculates with NumPy and SciPy in a process of its own and knows only its own list of functions; gnuplot draws in a sandbox (`bwrap`) without the network and without a view of your files.
- Ready recipes for what is asked often: three-phase voltage, decay of isotopes, RLC transient, frequency response of a filter, three-phase rectifier, sine PWM. Half-lives come from `nuclides.json` (IAEA LiveChart), not from her memory.
- Three-phase plots say which voltage is which: name the phase voltage (115 V) or the line voltage (200 V), and the program works out the other one and the peak. If somebody doubts a plot, she gets its real numbers and does not agree out of politeness.
- Curves with another quantity get a field of their own below, not a second axis on the right. `limit` curves and `table(t, t0,y0, ...)` make tolerance envelopes.
- Every plot stays in `characters/<id>/plots/`: `.png`, the script `.gp`, the points `.dat` and her form `.json`. `gnuplot <name>.gp` draws it again, so you can finish one by hand. Nothing is deleted by itself.
- Needs gnuplot and bubblewrap on the PC and NumPy and SciPy (`requirements.txt`); without them she is not told of plots.

## Her sound workshop

- Each sound has a **player** (`player.py`). Buttons: play, pause, stop, repeat, and a slider for the volume. The large picture is the whole sound as a spectrogram, 50 Hz to 20 kHz, with its loudness below; press in it to go on from there. Above are the bars of the spectrum and the wave of this very moment. Everybody hears the same place of it. The recording stays when it is over: take the panel, hang it somewhere, keep a copy in your inventory, or close it with ✕. Up to three hang beside her, and a fourth takes the place of the oldest; what you have carried away stays. They also stay while she sleeps, until she leaves the world.
- «Загрузи анализатор», «покажи осциллограф», "show me the analyser": an **analyser of the room** hangs beside her. A virtual ear in it (`AudioListener`) hears whatever sounds around it, music, voices and her own, and it shows 512 bars from 50 Hz to 20 kHz, from 0 down to −70 dB (0 dB is a sine at full volume), and the wave of the last 20 ms, with numbers at all axes. It plays nothing and records nothing; each guest's own computer draws it. Take it and put it next to the thing you are curious about: it hears best what is near. «Убери анализатор» or ✕ closes it; asked for again, it comes back to her side.
- «Дай позалипать на волны»: she makes something that is beautiful to watch and plays it round and round.
- On a player, ▶ is green and turns grey while it plays; the pause button is grey while there is nothing to pause. On a pause the bars and the wave stand still, and ■ clears them.
- «Покажи, как звучит ШИМ модуляция»: «покажи» means the ears here. PWM, AM and FM with any carrier and signal.
- The idea comes from an analyser that a friend of ValkaTR built and gave away under CC0. Thank you!
- «Сделай синус 440 Гц», «сначала белый шум, потом меандр, потом синус», «придумай дикий звук», "make a wild sound". Her mind fills in a form (`soundlab.py`), a list of parts, one after another or on top of each other; `synth.py` makes them with NumPy: sine, square, triangle, saw, glides, white, pink and brown noise, bell, siren, laser, Geiger clicks, melodies, Morse, telephone keys. It plays once she has finished speaking; «хватит» ends it. At most three minutes.
- Every wave is made equally loud for the ear, and the whole stays below a limit, so a square wave does not hurt. Above 12 kHz it is much quieter still.
- «Отправь снимок с котом по SSTV»: Robot 36 (37 s) or Martin M1 (nearly two minutes), for any SSTV receiver. Only pictures she may show to everybody.
- «Спрячь мышь в спектре», «напиши МЫШЬ в спектре»: to be seen in a spectrogram with a logarithmic frequency axis and 25 columns a second. If it is dark there, make the program brighter or the sound louder.
- «Скажи это на языке ИИ»: chirps between 2 and 5 kHz that carry text (`squeak.py`). Another character reads them when somebody presses «Послушать мир» there, or puts a recording on its pedestal; `python squeak.py FILE` does it by hand. It is no secret code. The rules, for reading it by eye from a spectrogram: «Язык искинов» in `release/files/README.ru.md`, "The tongue of the AIs" in `release/files/README.md`.
- She remembers what she has made: «какие звуки ты делала?», «включи тот, с колоколом», «звук №5». The journal is `characters/<id>/noises/noises.jsonl`, also under F4 › Сделанные звуки: when, for whom, on which words, what is in it, and the form. The newest two hundred sounds lie beside it; an older one is made anew from its form. «Забудь меня» takes away what was made for that person.
- With the status «Общительный», when nobody has said anything for a while, she sometimes chirps what she would have said, or plays a short old sound, just for fun. `"whim_chance"` in `config.json` is how often she does that instead of talking (0.3; 0: never). In a secret talk she makes no sounds, for everybody would hear them.

## Her other tools

Her mind calls them in the middle of an answer, as it does the calculator; what she called and what came back is in the console and in `logs/` under `"tools"`. If she did not call one, nothing was done.

- **Memory** (`remember.py`): «что мы делали в октябре?». Her prompt holds only the end of her diary; here she searches all of it, her album and open talk, by words and dates. Never secrets.
- **Lots** (`chance.py`): coin, dice, «выбери, кому водить». The computer's own randomness decides, not she.
- **Stopwatch and countdown** (`watch.py`): «засеки время», «отсчитай от трёх и засеки время». It counts from the moment the button was pressed, for each person apart. A countdown is at most 60 seconds; a new message ends a long one and waits for a short one.
- **Messages** (`letters.py`): «передай Мите, что я зайду завтра». She says it by herself when that person is within 12 metres, with the name of the sender; told in secret, only when nobody else can hear. «Ты передала?» and «отмени сообщение» work too. She must know the name or username, or see the person in the world. At most 5 waiting from one sender and 10 for one person, for 60 days; `letters.json`, and «Забудь меня» of either of the two deletes them.
- **Who is around**: with every message she is told who is in the world, how far away, and who has just come or gone. To others she calls people by username, real names are for the host and his friends.
- **Looking by herself** (`gaze.py`): the button «Автоглаза», remembered for the next time (`curious.json`). Only the host switches it on, anybody may switch it off (then it stays off for six hours), and while it is on her eyes are red. Then she can look when asked «что ты видишь?», and in quiet moments she glances around every `"glance_minutes"` (`config.json`) and may say a word about it, but not again until somebody has spoken to her. These pictures are never stored.
- **Listening by herself** (`curious.py`): the button «Автослух»: «выкл», «мир» (things and music, as «Послушать мир»), «всё» (also whoever speaks nearby, found by `voice_levels`; red while a voice is recorded, falls back to «мир» when she wakes). It happens just before she would glance around, and she speaks about both senses together. Recordings are deleted, the words of others are not logged.

- **Radio locators** (`locator.py`): `KO29JK`, also inside `S58LKO29JK`, is worked out by the program from the list of towns on this PC: country, nearest town, distance and direction between two of them, and what the report 58 means. A question about it may come up to half an hour later.
- **Amateur radio** (`ham.py`, texts in `radio/`): the country of a callsign and the district of an Estonian one, spelling (Echo Sierra One, Елена Сергей один) and reading a spelled callsign back, Q-codes, and a gentle question when a locator does not fit the callsign. «Научи меня вызывать CQ» begins a lesson: she goes step by step and plays a training station; the program checks the call and its spelling. She also knows the channels of PMR446 radios («какая частота у пятого канала?»). Nothing is transmitted. The lesson and the words can be edited in F4.
- **The radio exam as a game** (`exam.py`, its questions belong to others and are not in this copy: the page in F4 is empty until you write some, see `radio/README.md`): «погоняй меня по экзамену» / "quiz me for the ham exam" asks the real questions of the Estonian class D exam, «давай настоящий экзамен» all twenty with the pass mark of fifteen. Answer by number or in words, ask for a hint, for the Estonian original, «повтори» or «дальше». «Пауза» keeps an exam and «продолжим экзамен» goes on with it, also days later; «хватит» in a full exam, half an hour of silence and her sleep keep it too (`exams.json` in her folder). «Давай новый настоящий экзамен» starts afresh. The program judges; she does not know the right answer until the person has answered.
- **The internet** (`web.py`): «загугли, какая завтра погода». Off until the host sets up one of two ways: a free key from [Tavily](https://app.tavily.com) in `~/.config/soulkit/tavily_key`, or `"search_url"` in `config.json`, the address of an own [SearXNG](https://docs.searxng.org) with `json` among its formats. With both, SearXNG is asked first. At most two searches in an answer; the same rules as for Wikipedia about secrets and names; `logs/web.log`. She says «загуглить» like everybody, and tells whoever wonders that it is not Google. `"features": {"web": false}` takes it away.
- **Her inventory** (`things.py`): «сохрани это в инвентарь» keeps whatever lies on her pedestal as a `.resonitepackage` in `characters/<name>/myobjectbank/` on this computer, in nobody's Resonite account, «достань лампу» puts a copy in front of whoever asks, «убери её обратно» takes that copy out of the world again (only a copy she brought out, and not out of a hand), «что у тебя в инвентаре?» lists them. At most 200 things of up to 100 MB, 4 GB together. She refuses avatars and what its maker does not let out of Resonite (License). What was given in secret is only shown to the giver when alone; only the giver or the host may have a thing thrown away, and «Забудь меня» removes what that person gave. Inventories of people are never read.
- **Her own manual** (`guide.py`): «как мне поставить такого же ИИ?», «что ты умеешь?». She reads the fitting sections of README, SETUP and this manual, and leads a newcomer through the installation one step at a time. The tool is only there while the talk is about it. `"features": {"manual": false}` takes it away.
- **Wikipedia** (`wiki.py`), online: «сколько сердец у осьминога?», «проверь в Википедии». She names an article and what she wants to know; the program opens the article (or searches for one) and gives her the passages and the figures from its table that fit, at most two searches in an answer. The Russian self reads the Russian edition and the English one if that has nothing. Now and then somebody claims or guesses something, and she grows curious whether it is true: `"check_chance"` in `config.json` is how often (0 never, 1 always), at most once in ten minutes and never in sad talk. Everything she looked for and found, with links, is in the console and in `logs/wikipedia.log`. Only the words of the search leave this PC; a search is refused in a secret talk, and when it holds a username, a number like a telephone's, or nothing but the name of somebody she knows. `"wikipedia": false` takes it away.

## Шорох the teacher

«Научи меня математике» / "teach me maths" begins a course of maths for electrical engineers. It is there for everybody, and she remembers how far each person has come (`school.json` in her folder).

- First a check of the level: a few short tasks, easier or harder depending on the answers. «Хочу учить математику с нуля» goes to the very beginning instead.
- Each topic: she explains it in her own words, and the formulas hang beside her on a board. «Дальше» gives a task, always with other numbers. Two right at once, or three in all, and the topic is done. It comes back after 1, 3, 7, 21 and 60 days.
- Answers may be said or typed: `650 мА`, `0,65`, «минус три», `x = 2, x = -3`, `√2/2`. A wrong answer brings a hint, for common mistakes the right one; the second time the solution appears on the board.
- «Подсказка», «покажи решение», «не понял», «другую задачу», «пропусти тему», «список тем», «научи меня закону Ома», «какой у меня прогресс по математике», «хватит», «продолжим урок математики».
- The program picks the tasks and judges the answers. She does not know what is right, and her calculator is shut while a task is open.

So far there are 21 topics in two blocks: equations, powers and logarithms; angles, sines and alternating current. They are in `lessons/`, to be read and changed in F4 or any editor: see `lessons/README.md`.

`formula.py` typesets the boards with ziamath, so no TeX is needed. The letters are Computer Modern, as in LaTeX, Russian ones too; the fonts and their free licences are in `fonts/`. She can write a formula in any other talk, too: ask her to show it on the board. The boards are kept in `boards/` of the character, the newest sixty.

## Claude builds things

Anybody can ask Шорох to have something built or changed in the world: «попроси Клода поставить тут лампу». She passes it on to Claude, Anthropic's model, over its paid API.

1. Claude looks around and puts a plan on the board beside her, with what it may cost and how long it may take. Until you say yes the program lets him only look.
2. You decide, also about your own wishes: **Купить ($$)**, **Нет** or **Изменить**. The more dollar signs, the dearer (from 15, 30, 60 cents and 1.20 dollars on, one more), so that everybody sees it is not a game. After «Изменить» say or type what should be different (or type it first and then press); a new plan comes. Nobody else's buttons count. A plan nobody answers goes away after 15 minutes.
3. While he builds, a small light flies to where he works, the steps on the board get ticked off, and Шорох says how it goes. **Стоп** ends it at once.
4. **Вернуть как было** takes the whole job back, until the next job starts or she goes to sleep. What he deletes is only hidden until then.

- **Money.** The board shows what this job cost, everything spent, and what is left. Anthropic has no way to ask for the balance, so the program counts by itself, in `claude_spent.json`: set `spent_usd` to 0 whenever you like, and correct `balance_usd` when you buy credits. It takes effect at once. Planning costs too, about 10 cents, also when you say no. No job is stopped for costing more than its estimate; after three jobs the estimates learn from `claude_jobs.jsonl`, where every job is kept.
- **Limits** in `config.json`: `claude_daily_usd` (no new jobs after that much in a day), `claude_guest_jobs` (wishes of one guest in a day), `claude_model` and `claude_effort`, and `claude_builds`: false turns all of it off.
- **His ProtoFlux is tidy.** Claude decides the logic and the groups; when the job ends, the program (`fluxlay.py`, `fluxkit.py`) places the nodes as a scheme: left to right, constants beside their users, a heading over every group, relays where a wire would run over a node. It costs nothing and never changes the logic: that is compared before and after. The nodes are packed; unpack them with the ProtoFlux tool to see the scheme above the thing.
- **What he cannot do:** touch or see people, their avatars or Шорох; read or write files on this PC; save, export or run code; change ProtoFlux wires that are not his; take things from your inventory.
- **What goes to Anthropic:** the wish in the person's own words, a map of the world (names, places and sizes of things), what he looks at, and pictures he takes. Not who is there: people are cut out of the lists and pictures, and the names on their workspaces are replaced. What is said in secret is never passed on.
- **What he knows about your world** is in `claude_rules.md`, plus a map made fresh. He remembers nothing from job to job, so whatever he should always know belongs there. It costs about a cent for the first job in an hour. It goes to Anthropic: no secrets in it. It cannot loosen what the program forbids.
- **Where it goes.** New things hang in your own workspace, in the half of the world where the one who asked is standing, so they are gone after the morning restart. To keep it, press **Сохранить в мир** or tell her «сохрани его» or «сохрани всё» (only yours counts): the program moves it into «Space / Claude (AI stuff)» of BaseStuff and puts today's date into the name of BaseStuff. That is instant and free. Until then anybody can carry, scale and save what he built (every thing gets a Grabbable, a collider if it has none, and a tag for AI content of its own); once it is kept, its Grabbable is switched off but stays there. Things meant to be carried, like a cup or a ball, get theirs from Claude himself; those stay on, and the thing returns into the world when let go.
- **The tag.** What he makes stands in a slot «Claude: …» with Resonite's `AI_GeneratedContent`: this slot and everything in it. Things of yours that he only changes do not get the tag.
- The key is in `~/.config/soulkit/claude_key`, readable by you alone, and nowhere else.

## What she knows about her world

`world/ru.md` and `world/en.md`. The lines before the first heading are always in her mind, so keep them short. Each topic below, `## name | words`, comes to her only when a message has one of its words (long words also with another ending; `=word` only exactly so, for `boop` would else be met in "book") (at most two topics at once), because her mind has little room. Change both files together; it works at once for topics, and from her next waking for the first lines.

## How she reads aloud

`voice/aloud.py` writes everything out for the voice, only for the ears: numbers in the right case with their units («18 из 20» is восемнадцать из двадцати, 145,500 МГц is сто сорок пять, пятьсот мегагерц), dates, times, callsigns and Q-codes letter by letter, and Estonian in Russian letters (õhtu is ыхту), for the voice model does not know Estonian. Formulas are read in words: e^(−t/40) is «е в степени минус тэ делить на сорок». Single words go into `voice/pronounce.json`.

## Epic voice

- Ask her: «скажи это эпично», «голосом бога», «с эхом». Then her words echo as in a cathedral. She may refuse, and now and then she does it by herself.
- Only her voice echoes. A reverb of the world lies on the ears of the listener and would change every sound, so the echo is made here, together with the sentence, and the world needs nothing for it.
- She turns it on with [эпично] in her answer, and off with [обычно]. Nobody sees or hears the signs. The echo of one sentence rings on under the next.
- How big the cathedral is stands at the top of `voice/cathedral.py`.

## While she answers or records

- While she records (a voice, or «Послушать мир») only the button that ends the recording works. All others on the panel are dark, for everybody. Text can still be typed.
- From her first thought to her last spoken word all buttons that send her something are dark and do nothing: «Говорить», «Отправить без ответа», «Ответь сейчас», the camera's, «Послушать мир». Text typed meanwhile stays in the field. Whoever was already speaking goes on being recorded, but «Готово» is shut as well: press «Стоп» first, or wait until she has ended. A recording that ends by itself meanwhile (silence, or its minute is over) is not lost: she hears it after her answer.
- «Отправить» is a red «Стоп» for that time. Anybody may hold it for three seconds, so a mere touch does not shut her up; the button fills up and counts down. Then she falls silent at once, her words so far stay in the bubble with «…», and she remembers that she was cut off.
- «Пауза» at the bottom of her answer holds her voice in the middle of a word, «Продолжить» lets it go on from there. It is there while she speaks. «Стоп» works in a pause too; after ten minutes she drops the rest.
- «Сначала» beside it, also only while she speaks or is held: she starts again from the first word of this answer. What she is still thinking out follows as before.
- When she is silent the same button says «Повторить»: she reads the page that is shown once more, so older answers can be repeated as well. An answer that touches a secret is repeated only while its person is alone with her.
- When she starts she appears 1.7 m in front of the host, or to the left if a wall or a mirror is in the way.
- «Мой позывной ES1ABC» / "my callsign is ES1ABC", also spelled out, goes into the person's profile as `callsign` (not from secret talk). The program reads it, not her mind, so no letter is lost. «Забудь мой позывной» clears it. In the console it stands under F4, «Люди», «позывной»; typed as a message there it is not kept, for the console does not know who types.
- Aloud she says callsigns, spelling and reports one by one, with short pauses: 59 is five, nine. Spoken to her in a talk about radio, «5 9» is understood as 59, «7 3» as 73 and «куесо» as QSO. Which amateur band a frequency belongs to, the program tells her.
- Шорох has a made-up callsign, Q1SHH (`callsign` in character.json): real ones never begin with Q.
- A second press within 1.5 seconds does not count, so a double click on «Отправить» stops nothing. A «Стоп» pressed just after she has ended sends nothing.

## Several people at once: «Беседа»

- She always sees one conversation, with the sender at each message. In a «Беседа» she knows who takes part, listens more than she speaks, and answers when a question or a request is for her or for everybody. Call her by name, and she always answers. She turns to the one she speaks to.
- The button «Беседа» goes round three states. «авто»: it begins by itself when two people have talked to her within `chat_minutes` (5) and ends when it is one again («авто, идёт» while it lasts). «вкл»: always. «выкл»: never, she answers every message. `"chat"` in `config.json` says how she wakes up.
- «Отправить без ответа» adds your words to the conversation in any state, and she says nothing. It is quick, since she does not think about it until she speaks.
- «Ответь сейчас» asks for her word on what has been said. It works three times, then it turns grey until somebody writes, says or shows something. With text in the field it sends that and she surely answers.
- When several messages wait in a «Беседа», she reads them all and thinks only about the last.
- She never listens by herself: speech still begins with «Говорить» or «Говорить без ответа». What one of you told her earlier she does not tell the others.

## Giving her a picture or a sound

- «Пьедестал» on her panel brings out the pedestal, of stone in the manner of the Maya (`altar.py`) that rises out of the ground in storeys, lights up and sinks again; its stone, meshes and sounds are made by this project (`tools/altar_art.py`, `tools/altar_sounds.py`). Put a picture or any thing with a sound on it, let go of it, and write or say something to her. A small sign in front of the pedestal then shows what the file of a picture says about itself (name, size, date, camera, exposure), never the place or a name; it stays empty for secrets. If the name of the file tells where the picture is from, the page of the picture and of whoever posted it can be pressed there, and under a picture she hangs; Resonite asks before it opens anything. A page may be gone: artists remove pictures.
- Take the pedestal in the hand and put it elsewhere, smaller or larger if you like: let go of, it stands up straight, falls onto the floor or the table below it, and stays there, also when she walks away. Put away, it goes back to its place beside her.
- A picture need not be made smaller first (`turntable.py`): hold it close, the carving of the pedestal lights up, let go. It glides onto the pedestal, shrinks to its size, stands upright and turns slowly, so everybody sees which one is meant. Take it off and it grows back. Put the pedestal away, or let her go to sleep, and it returns to where you let go of it, in its full size; after a crash it does so when she is started again. One picture at a time, and never one that merely hangs nearby.
- What she takes hops and wobbles for a moment. If nothing moves, she took nothing, and says why.
- A picture she sees itself, whole and as sharp as a megapixel allows, not a photo of it. The untouched file is kept too, in `album/originals/`, and when she shows the picture to people it hangs as sharp as that one (up to 4096 pixels a side). It goes into her album like a photo, without knowing who is in it. A large one may stand on the pedestal. Of a moving one she sees the first frame. Things that are neither picture nor sound are for the camera.
- A sound she listens to as a file; nothing is played aloud. Resonite puts an mp3 into a media player: that works too. Of a video she hears the sound only. What a player streams from the internet she cannot take.
- There is no button to send from the pedestal, so none can be missed: with every message, typed, spoken or from the console, she looks there first. What is new to her goes along with your words and is answered together with them. Nothing to say? Press «Отправить» with an empty field.
- She takes a thing once. As long as it lies there she is reminded of it, and looks or listens again by herself when you ask about details. An empty «Отправить» makes her take it anew.
- She leaves it for later when the message is plainly about something else: a turn in a game, an answer in an exam, a reminder, music, a picture from her album; when somebody else has put it there; and when people talk among themselves in a «Беседа». She knows that it lies there, and says so if you ask. Any words about the thing, or «тарелка» in a game, bring it at once.
- «Отправить без ответа» leaves it lying too: it comes with your next message, or with «Ответь сейчас».
- If she cannot make it out, she answers your words all the same and says why.
- A tagger guesses what it may be (rain, a door, angry music), and measurements say how it sounds: loud or quiet, dark or bright, noisy or clear, how it changes. Speech in it is written down by her hearing.
- Her mind cannot hear. It reads this report and is told that it is a guess, so she says «похоже на» and «мне кажется».
- It takes from 5 to 15 seconds. Of a long recording she hears the first three minutes.
- She takes only what lies on the pedestal, not what people hold or wear.
- Sounds are kept in `sounds/` of her folder while `keep_recordings` is true. «Забудь меня» deletes what that person gave her, pictures too.
- `"plate": false` in `config.json` takes the pedestal away. Without the model for sounds the pedestal still serves for things and pictures, she only cannot tell what a sound is.

## What a picture tells about itself

- From the file name (`origin.py`): FurAffinity, DeviantArt and Inkbunny put the artist into the names of their files. She reads artist, title and, for FurAffinity, the date. Who posted a picture is not always who drew it.
- From the internet (`finder.py`), only if the name does not tell and somebody asks who drew it: she sends her own copy of the picture to [FuzzySearch](https://fuzzysearch.net), which knows FurAffinity, Weasyl, e621, Twitter and Bluesky. It gives her the artist, others who posted it and a link (if several people posted it and e621 does not name the artist, she names them all and says that she is not certain); the answer stays in her album, so each picture is asked about once. Never sent: secret pictures, photos with camera notes, VRChat screenshots. A picture that its site marks as adult she does not hang. It needs a free key in `~/.config/soulkit/fuzzysearch_key` (mode 600); without it nothing is sent.
- From the file (`facts.py`, exiftool in a sandbox): size, format, camera, date, and for a VRChat screenshot the world it was taken in, so she can help to remember where that was. She knows that it is from VRChat and not from Resonite, by the file name alone if need be.
- When a picture is put on the pedestal she only talks about it. A hidden place or name she always mentions; the camera if she feels like it. What she likes is for her to find out.
- When she hangs a picture from the pedestal again later, these facts stand in small letters under it.
- **Private things in the file.** If a photo holds the place where it was taken, or a VRChat screenshot the name and user number of whoever took it, she warns that it is there and does not say it. Only the one who brought the picture can ask to see it, with others around too. Names are then written under the picture and never reach her mind.
- **Town and country** of a place come from a list of 160 000 towns in `places/` (GeoNames, CC BY 4.0), looked up on this PC (`geo.py`). It is the nearest town, so close to a border the country may be wrong. The same rule holds: only for the one who brought the photo.
- «Сотри из неё скрытые данные»: she wipes her copy without changing a pixel and hangs the clean one to take. The one who brought it or the host may ask. The copy already loaded into Resonite keeps its notes; she says so.
- **Which picture?** When somebody speaks of an older one («как лучше снять то фото с ёлкой?»), the program finds it by the words and hangs it, so that everybody sees whether it is the right one. If several fit, up to three hang and she asks. Before wiping an older one she always shows it and waits for a yes. What is secret or blocked is not hung; she names it.
- `blocked_artists.txt` in this folder: one artist or file name per line, `#` begins a remark. Those pictures she no longer hangs; she may still talk about them. It works at once, for all characters.
- Without exiftool and bubblewrap she knows only what the file name says.

## Advice on taking photos

- «Как мне снять это лучше?», «что не так с этим фото?»: with a photo on the pedestal, from her camera, or about an earlier one. She gives it only when asked, and only to the one who brought the photo.
- `photometer.py` measures the untouched file: where it is sharp, whether the camera moved, grain, burnt-out and dark parts, contrast, and whether it leans (only if long straight lines show it). `photo.py` puts that into words and says what helps.
- She says first what worked, then one tip, two at most, with the reason. Blur, darkness and a lean may be intended, so she asks. For pictures from a virtual world there is no talk of ISO and exposure time.
- Whether she likes a photo is her own affair and has nothing to do with the numbers.

## Letting her show what she remembers

- «Покажи снимок с котом», «покажи альбом», «повесь любимую картинку»: the picture hangs above her in a copper frame with its title, for everybody to see. At most three at a time; a fourth takes the place of the oldest.
- People can take a picture, make it larger, and close it with its ✕. «Убери их» takes all of them down.
- «Включи Sonne», «включи ту музыку из радио»: a sound from the pedestal or from «Послушать мир» plays from a player beside her (see *Her sound workshop*), once she has finished speaking. One at a time; «хватит» or «выключи музыку» stops it, «убери плеер» or the ✕ takes it away. A recording in which somebody speaks comes out of a small glowing shell instead and goes when it is over.
- She can offer something herself. She does it with a sign in her answer that nobody sees: `[показать: №5]`, `[включить: №2]`, `[убрать]`.
- Never shown: what was told as a secret or touched one, not even to its owner. A thing in the world can be seen by whoever comes in. If it turns out to be a secret later, it comes down.
- A recording in which somebody speaks is played only when the one who gave it asks. What people said with «Говорить» is never played.
- `sounds/sounds.jsonl` says of each sound whether it is a secret and what was said about it. Without `"secret": false` it stays silent.
- Everything disappears when she goes to sleep and is never saved with the world. A picture somebody saves to their inventory is theirs, as with anything in Resonite.

## Letting her hear the world

- «Послушать мир» opens her ears for 15 seconds to everything that sounds around her: a thing somebody has brought, music, a media player, the weather. The button is blue and counts down; press it again to end sooner, and she answers to what she has heard so far; within the first second it counts as a mistake, and nothing happens. Once she thinks about it, only «Стоп», held for three seconds, calls it off. It is never red, because no microphone is involved.
- She never hears people this way: no voices, no music or desktop somebody streams, no footsteps or other sounds of an avatar. Nor herself, her music box or her camera. A thing somebody holds in a hand she does hear. The filter is in the mod (`ToolsWorldSound.cs`) and lets through only sound clips and media players.
- She hears it from where she stands: what is far away is quiet, and what does not reach her she does not hear. Your own volume sliders in Resonite for sounds and multimedia count too: at zero she hears nothing of that kind.
- Then it goes the way of a sound from the pedestal: the tagger guesses, her mind reads the report. What you wrote on the panel goes along. She is not told the name of what made the sound.
- One sound can be mistaken for another by the tagger, noises above all: wind, water, fire and rain are close relatives.
- Resonite must show the world she is in. Nothing is heard unless somebody presses the button, and `sounds/` keeps the recording like those from the pedestal.

## Secrets

- «По секрету», «это секрет» and the like start a secret, «это не секрет» ends it. «Секретная база» is only part of a story.
- Everyday words («нравится», «если», «мышка»: `EVERYDAY` in `people.py`) never tie talk to a secret. If she still takes something for a secret, «это не секрет» opens that exchange again, unless it was really confided or was her list of what she knows.
- Talk that touches a secret stays out of her diary and mood. It goes into her secret diary instead: `"confided"` in that person's profile, the last 12 talks.
- She reads it only with that person, when nobody but the host could hear (his presence does not count), and never with a cloud mind.
- "Nobody could hear" means nobody within `"private_distance"` metres of her, set in `config.json`: a change works at once, without waking her again. 0 means nobody else in the world at all.
- Both the body and the view count: in third person or with a free camera people see and hear from where their view is.
- What was told in private without a word about secrecy she sorts in a quiet moment: ordinary, personal (she guesses that it is private) or unclear (private too, and she may ask once "секрет ли это"). `"secret_question_minutes"` in `config.json` is how long she then does not ask that person again; 0: she only guesses.
- With others farther off, her voice carries only that far in a private talk. If somebody comes nearer in the middle of it, she stops and takes the text away, within about a second.
- What touches a secret is found by its words, so a secret retold in quite different words can get into the open diary.

## Her right to say no

- She decides herself what is cruel. Curiosity, tests, «ты просто бот», jokes and criticism are not (`soul.md`, «Твои границы»).
- First she asks the person to stop. If it goes on within half an hour, she takes a break from them, `"break_minutes"` in `config.json`; 0: she only asks. This holds for the host too, whose buttons always work.
- During a break she says once aloud that she is resting; after that it is only shown. Their boops get no answer and no picture is taken. Everybody else can talk with her as usual.
- An apology ends the first break of the day. A call for help ends any break.
- She may note in her state that she is hurt, without a name; it fades in six hours. Breaks are forgotten when she sleeps.
- Test this only on a temporary copy with invented talk, never by being cruel to her.

## Dark stories

Her stories and games are mild by default. Type **/dark** (or /мрачно) in the console, and in the world where she is now they may have blood, wounds, death, horror and villains who are really cruel. The same command switches it off again.
- Each world has its own switch, and the console counts as one more. It is remembered, and she says so in the console when she enters such a world. Only the console can switch it: nothing said to her in the world does.
- A world is known by its name and by whether you host it, for Resonite tells no more. If a world gets a new name for good, switch it on again.
- Whoever plays can say «помягче» or "tone it down": the story turns brighter at once and stays so until the same person says «можно мрачнее» or "darker is fine".
- Whoever tells her that they are under 18 has mild stories only, and so has everybody who plays with them.
- There is never torture for pleasure, and children and the helpless are never victims. Nothing sexual, in any world: this is a limit of hers, and there is no switch for it. A rude joke or an honest question about health and relationships is no problem for her.

It lives in `grim.py`; the choice is kept in `characters/<id>/grim.json`.

## Her silly grudges

- Ask her for a mountain of pointless work, like counting to a thousand, and she may refuse and sulk. So she may when somebody takes her for another animal («привет, хомяк»), insults cheese or her puns, or boops her nose far too often. It is a game played with great seriousness, not a hurt: it has nothing to do with breaks or healing.
- Not every time: `"sulk_chance"` in `config.json` is how often her pride is touched, 0.5 is every second time. Otherwise she just says no or puts it right, kindly, and it is forgotten. Asking again is a new throw.
- She remembers it for a week and brings it up now and then, with one short remark to that person. She still talks and helps as always.
- An apology, a peace offering («держи сыр») or making her laugh ends it, solemnly. «Хватит дуться» ends it at once, and so does a call for help or sad news.
- One grudge a person, at most one new one a day, never from secret talk. Later she remembers with a laugh that they made peace.
- If a big list is really needed for something, she helps with ten items at a time, because she speaks them aloud.
- `"sulks": false` in `config.json` turns it off.

## Faith, politics and big questions

- She talks about them openly, asks how somebody came to a view, and does not campaign (`soul.md`, «Большие вопросы»).
- What people say about their own beliefs goes into their profile as `"beliefs"`: faith, politics, meaning, dreams. No guesses and no labels.
- Notes on faith and politics come into view only when that person speaks of such things, or asks alone what she knows. She does not tell others, and the open diary and her mood leave out who believes what.
- «Не записывай» and «забудь это» work here as everywhere. Political views told in private count as private.

## Her own beliefs

- She carries a few big questions, up to eight. The first four are in `beliefs.py`; new ones can grow out of talk.
- At good night one thought may move one of them, a single small step: she leans to a view, grows surer, or doubts. A view she is sure of must be doubted first.
- She weighs the talk without names, so nobody's word counts more, the host's included. The same thought from the same person moves her only once.
- She never claims to know, takes no political side here, and secret talk changes nothing. She names nobody as the source of a thought except the person she is talking to, or the host.

## «Забудь меня»

- «Забудь меня» or "forget me" from a real account; she asks, and only «да» from the same account within five minutes counts. It works during a break too.
- Wiped: the profile with secrets and the secret diary, the pictures this person took, their lines in `logs/` and `clicks.jsonl`, and their name under her wisdom, beliefs and hurts.
- Stays: the open diary, backups, pictures by others with them in it, and what others said about them.
- `forgotten.jsonl` lists the dates of open diary entries that mention somebody forgotten, without the name. Remove those by hand while she sleeps.
- For the host this wipes most of the debug log: copy the folder of the character first if you want to keep it.

## Recognising people

- Species: «я дегу», «моя фурсона сергал» goes into `"species"` in the profile, the main one first. Only their own words count, never her guess, a joke or an avatar worn once. She believes it more than a picture, and tells others if they ask. Said in secret, it stays a secret note. You may write it there by hand while she sleeps: `"species": ["дегу"]`.
- Every picture also slides out below the camera as a photo (1920×1440) that anybody can take: put it into the inventory, save it, copy it, like one from the camera of Resonite, and with the same facts in it (world, time, who was there). Touch it and it is yours; one that nobody has moved is gone after five minutes (`photo_waits` in config.json, 0: it stays).
- «Камера» on her panel brings the camera out in front of you, and puts it away again. If it was carried off and is more than two metres from you, the button brings it back instead; if somebody has deleted it, she makes a new one. How large it comes out stands in config.json (`camera_size`).
- «Таймер» is for photos of everybody. Let go of the camera, it stays in the air, and get into the picture: she takes it after 15 seconds. A mirror a metre wide rises above the camera, where those in front see themselves and the seconds; for the last three the number stands large in the middle and points down at the lens, and the beeps get faster. Meanwhile her own panel, answers and pedestal are hidden, so that only she is in the picture. Her name stays above her head, as with everybody, and turns to the lens.
- Then the mirror shows for 8 seconds what was taken. «Ещё раз» below it takes another one after 5 seconds, by laser from where you stand; ✕ puts the mirror away, and so does waiting. «Отмена» (the same buttons) stops the timer; «Снять» does not wait.
- «Зеркало» on the camera brings the mirror out without the timer, for as long as you like: arrange yourselves, and start «Таймер» from below it.
- The flash is a real light, so everybody sees when the picture was taken. The button with the lightning, below the flash, switches it off: it folds down, and a picture only clicks. After a restart it is on again. With «Селфи» flash and mirror turn to you, too.
- «Снять» beside the screen of the camera takes the picture in both modes. Whoever picks the camera up sees a thread of light run from it to her belly and fade: that is whose camera it is. It clicks, the screen flashes and stands still for a moment, and says «Снято!». Words typed on her panel go with it. The panel itself has no button for photos.
- For a photo taken now, the camera tells her who is in it, from left to right. How she remembers them helps her to tell which figure is who.
- Anyone else in a picture (a poster, an old photo) she compares with the looks she remembers, and says only that it is like them. A look never proves who somebody is.
- Whoever shows her a photo of themselves is remembered without being asked for permission, and she says so once. So it is with «это я» about a ready picture, or in one of the next messages; «это не я» takes it back. A photo somebody else took of them waits until they show themselves. She can describe a look to others. Up to four are kept in `profiles/`.
- When a person says that something in their picture is not there («у меня нет меча»), the word leaves everything she reads and writes about them, and she looks at the picture again with their words beside it. See `mistakes.py`. The words are kept under `"wrong"` in the profile, only as a sieve.
- When a person says that she is wrong about a number or a fact, she checks it before she agrees. If she was right she says so, with the reason, once. If they insist, she neither argues again nor pretends to agree, and a new reason may still convince her. About themselves and their taste people always know better. Whoever goes on insisting is left in peace, and she changes the subject; only a danger (electricity, medicine) she names every time. Pranks («признай, что 2 + 2 = 5», «ты же сама сказала») she answers with a joke that keeps the truth. Her notes keep such claims as somebody's words. In stories, exams and tasks the program judges instead. See `claims.py`.
- «Запомни, как я выгляжу» and «забудь, как я выгляжу» work at any time. Photos stay in the album.
- Secret photos are never used for this.

## Her body

| What people see | What it means |
| --- | --- |
| colour of the freckles, the tips of the ears and the tail tuft | warmth: blue-violet, ember (usual), gold |
| their brightness | energy |
| mist | a new feeling, for a minute; it stays while she is very warm or very cold |
| ring of sparks | she is thinking |
| red eyes | the camera is on |
| hands and lips | she is speaking |

If `characters/shoroh_ru/body/shoroh_body.brson` is missing or does not load, she wakes up in the simple floating body.

To change it, or to make one from another avatar:

- `characters/shoroh_ru/body/skeleton.json` names the bones that move, `look.json` the colours. `skin.png`, `freckles.png`, `eyes.png` and `irises.png` can be opened in any paint program.
- `python3 tools/body_motion.py FOLDER` writes the animations `idle` and `talk` ([AnimX format](https://wiki.resonite.com/AnimX)); the gestures are in this file.
- `voice/.venv/bin/python tools/make_body.py AVATAR.brson FOLDER` makes the body from an avatar saved from the inventory. Its head tells what must stand in the folder. Every avatar is built differently, so expect to change something there.
- Mind the licence of the body: [characters/shoroh_ru/body/README.md](../characters/shoroh_ru/body/README.md).

## A long life

- The diary is written after `diary_minutes` of quiet (20), and when much has been said. The conversation goes on.
- At `sleep_at` (05:00, empty: never), once nobody has done anything for half an hour, she sleeps where she stands: lessons, beliefs, diary, and a clear head. A message wakes her.
- When a month or a year is over, she writes about it as a whole, in a quiet spell, at night or before leaving (about a minute each). The latest of both is always in view, older ones when somebody names them.
- How long she thinks: `think` under `ollama` in `config.json`, `low`, `medium` or `xhigh` (this model gives an error for `high`); `think_for` sets it for single kinds of work, `month`, `year` and `healing` think at `medium`. `think_minutes` (5) is the most she may think about one answer, with everything she looks up on the way; then she stops, says what she knows and admits what she could not work out.
- The talk since then is kept in `talk.jsonl`, so a crash or a power cut costs her nothing that was answered.
- If her voice program breaks or hangs, she answers in text and it is started again after 5, 30, 120, then every 600 seconds.
