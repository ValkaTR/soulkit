# A character with an account and a computer of their own

Such a character is not an object in somebody's world but a user like you: it has a Resonite account, opens its own home, comes when it is invited, answers in the Contacts tab and walks away when it has had enough. These files run it on a second computer (an NVIDIA card with 11 GB is enough, 32 GB of ordinary memory).

Read Resonite's rules about bots and accounts before you make one, and say in its profile that it is an AI.

1. On the second computer, clone the project into `~/soulkitx` and run `./setup.sh`: choose the small mind (for 11 GB) and an account of their own, then go on with step 4. By hand: follow [SETUP.md](../SETUP.md) up to step 5, with voice engine "fast" (`voice/fast.py` says what to install).
2. Run `.venv/bin/python tools/first_steps.py` and answer `own` to the last question. It writes `characters/shoroh_ru/config.json` from `own_account/config.example.json` (made for a graphics card of 11 GB; with a larger one take out `small_mind` and what you like of `features` and `ollama`). These settings are laid over the common `config.json`, where all of them are explained.
3. The mind: `ollama create soulkit-small -f own_account/Modelfile`.
4. Log in to Resonite there once with **the character's** account, and put on an avatar you may use. The program puts name and panel beside it. (The body in `characters/shoroh_ru/body/` is for a character without an account.)
5. `resonite.sh` starts Resonite without Steam, at 30 pictures a second, with a silent sound device as the microphone. It expects Proton 10 and the Steam runtime "sniper" installed through Steam. Login and cache lie in `~/soulkit-own/resonite`.
6. Optional: `resonite_update.sh login` once, and `keeper.py` keeps a copy of Resonite fresh. It needs steamcmd in `~/soulkit-own/steamcmd`. The password goes only to steamcmd.
7. To live in the background and wake up with the computer: `./start.sh service install`, then `./start.sh`, which starts the service and opens its console (Ctrl+C closes only the window). [More about the service](../README.md#as-a-service). So that it also runs while nobody is logged in: `loginctl enable-linger`.

`keeper.py` looks after that Resonite: starts it, starts it anew when it hangs or grows too big, and as the last means restarts the computer. It also closes worlds the character was a guest in, fifteen minutes after leaving them, in case you go back there; `"tidy_minutes"` under `resonite` in the config changes that, 0 keeps them open.

In the Contacts tab you can write: *any updates?*, *update the engine*, *update Resonite*, *switch to stable*, *enable auto updates*, *restart Resonite*, *shut down the computer*, and *help* shows the rest.

Other friends of the character can write there too, or send voice messages: it answers them as it would in the world, and visits whoever invites it. It decides itself whom it invites to its own home; *don't invite Mila to your home* or *you may invite anyone to your place* overrides that. Its status is yours to choose: *go invisible*, *set your status to busy*, *be sociable*; while it sleeps it is shown as away. Friend requests are accepted by themselves. If you would rather decide each time, write *do not accept friend requests*, or put `"friends": false` under `resonite`.

**From your own computer:** copy `console.env.example` to `console.env`, write in where the character lives, and run `console.sh`. The real console opens; Ctrl+C closes only the window. `console.sh help` lists the rest (sleep, wake, restart, update). It needs ssh with a key.
