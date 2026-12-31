# Games she leads

## dnd: Dungeons & Dragons, the 2024 rules, levels 1 to 5

`dnd.py` counts, `master.py` lets Soul tell the story. Everything here is plain text that can be changed in any editor:

| file | |
|---|---|
| `classes.txt` | six classes |
| `weapons.txt`, `spells.txt`, `monsters.txt`, `skills.txt` | the numbers, with English and Russian names |
| `adventures_ru.txt`, `adventures_en.txt` | ready adventures, our own; add yours in the same form. Level 0 is the first one for a beginner |
| `companions_ru.txt`, `companions_en.txt` | imagined companions: name, class, look, nature |
| `loot_ru.txt`, `loot_en.txt` | what the beaten may have on them |
| `lessons_ru.txt`, `lessons_en.txt` | the rules in plain words, one short hint each; also what she answers from when somebody asks about a rule |

For those who have never played: «Научи меня играть в D&D» or "Teach me to play D&D". They get a small gentle adventure, two companions, one hint at a time when it is first needed («без подсказок» switches them off), and in such a game a turn can be taken back («верни ход»). It is practice for a table with living people, and she says so.

Companions: up to three, four heroes in all. She speaks for them, the program plays their turns after the player's, and the player may tell them what to do («Бруно, лечи меня»). One can be called or sent away between fights.

In the console every throw stands on its own line, after it who lost or got how much health, and at the end of a turn how everybody stands.

A scene can be prepared in peace: «заспавни скелета» / "spawn a skeleton" only puts him there. The fight begins when the player strikes or says «начинаем», and whoever begins it acts first. The beaten stay where they fell, with their loot, until the heroes move on: «обыскиваю скелета». In the console (F4) all of them can be seen and changed; a point of health puts a beaten one back on his feet.

What differs from the book:
- a prepared fight has no throw for initiative: whoever begins it acts first;
- no map: an enemy is near or far;
- a lone hero, or one with a single companion, has twice the health and meets lighter fights, because the rules are made for a party of four;
- spells need not be prepared, and every hero grows a level with each finished adventure;
- a lost fight means capture or another setback; death only if the player asked for it;
- left out: two-weapon fighting, feats, species traits (a fox or a dragon is a look), and some class features.

This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
The numbers were shortened, put into tables and translated into Russian.

## red: the dark future, in the manner of Cyberpunk RED

`red.py` counts, `street.py` has the words for Soul and her referee. «Поиграем в киберпанк», "Let's play Cyberpunk"; for beginners «Научи меня играть в киберпанк». It works like the game above: hints, companions, a turn taken back, F4, the console.

| file | |
|---|---|
| `numbers_example.txt` | all the numbers, made up by us so that the game can be played at once; the form is explained in it |
| `numbers.txt` | not here. If you own the book, copy the example to this name and put in the numbers of your book. Git ignores this file, please keep it to yourself |
| `roles.txt`, `skills.txt`, `weapons.txt`, `armour.txt`, `covers.txt`, `ware.txt`, `injuries.txt`, `enemies.txt` | what things are called, and our own short descriptions |
| `forms.txt` | animal shapes by biosculpting, and by which words of a look they are known: a fox gets a keen nose |
| `adventures_*`, `companions_*`, `loot_*`, `lessons_*` | all our own; add yours. Rank 0 is the first job of a beginner |

One can say, among other things: «прячусь за машину и стреляю в громилу», «целюсь в ногу», «очередью!», «прижимаю их огнём», «обхожу сбоку», «трачу две удачи», «смотрю ему в глаза», «взламываю турель», «покупаю инъектор», «еду в логово».

What differs from a game at a table:
- no map: an enemy is close by, at a distance or far away;
- a turn is one move and one action, and everybody who can dodge does so by himself when it is better for him;
- enemies have about two thirds of their health and may run when wounded or when a fight drags on, so a fight takes some minutes and not an evening;
- a lone hero has the health of the book and meets fewer enemies;
- a lost fight means waking up at a ripperdoc's with a bill; death only if the player asked for it («насмерть»);
- cyberpsychosis never takes a hero away; a ripperdoc refuses before it comes to that;
- hacking is one throw, there is no net to walk through yet;
- left out: vehicles in a fight, drugs, most special ammunition, reputation, hustles and rent.

"Soul, games/red" is unofficial content provided under the Homebrew Content Policy of R. Talsorian Games and is not approved or endorsed by RTG. This content references materials that are the property of R. Talsorian Games and its licensees.
