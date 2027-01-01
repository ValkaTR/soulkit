# Setting it up

**The short way, on Linux:** `./setup.sh` does all of steps 1 to 5, except the launch options in Steam, and may be started again at any time; `./setup.sh --check` says what is missing. What follows is the same by hand.

The order matters little, but each step can be tried by itself. You can stop after step 3 and talk in the terminal.

## 1. The project

    git clone https://github.com/ValkaTR/soulkitx.git
    cd soulkitx
    python3.14 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python tools/first_steps.py

`first_steps.py` asks for your name in Resonite, your user id, what your friends call you, whether Шорох shall be she or he, and which of the two ways into Resonite you want: under your account (`host`), or with an account of their own (`own`). It writes that into `config.json` and lets Шорох count the days from today. You can run it again at any time.

**She or he?** Try both: type `/he` or `/she` in the console while Шорох is awake, or press Enter on "Он или она" in F4. The voice, the words and the soul change within seconds, the memory stays. The usual choice is `"character_is"` in `config.json`. These papers say "she", as delivered.

**Another name?** `./setup.sh` asks for it. Later say it as the host, «У тебя теперь новое имя: Облачко!» or "Your new name is Cloudy!", or type `/name Cloudy` in the console, and confirm with "yes". `/name back` returns to the first one.

Шорох speaks of you as "he" at first; another of the questions changes that.

## 2. The mind

**The short way, on Linux:** install [Ollama](https://ollama.com), start it, and run

    tools/get_models.sh

It downloads the mind (Qwen3.8 27B), the voice and the ears, 20 GB, checks every file and puts it where it belongs; the mind goes into Ollama as well, which takes another 16.5 GB of disk. For a small card: `tools/get_models.sh small-mind voice ears`. `--help` lists all parts. Which mind for which card: [README](README.md#the-models-explained-simply). What follows is the same by hand.

**Qwen3.8 27B in Ollama** (needs about 17 GB of video memory):

1. Install [Ollama](https://ollama.com) and start it.
2. From huggingface.co download `Qwen3.8-27B-Heretic-Uncensored-BF16.i1-Q4_K_S.gguf` (mradermacher/Qwen3.8-27B-Heretic-Uncensored-BF16-i1-GGUF) into `mind_model/`, and `Qwen3.8-27B-Heretic-Uncensored-BF16.mmproj-f16.gguf` (mradermacher/Qwen3.8-27B-Heretic-Uncensored-BF16-GGUF) into `eyes_model/`.
3. `tools/make_mind.sh` checks the language model and makes `soulkit-eyes` in Ollama.

This model has had its refusals removed. Her limits come from `soul.md` and the code, not from the model, so test her yourself before she meets others. Any other model of Ollama works too, see "Other models" below.

**Qwen4 35B-A3B in llama.cpp** (about 13 GB of video memory and 17 GB of ordinary memory in saving mode, which reads long talks slowly; much quicker whole on the card, 21 GB, with `QWEN4_CACHE=all` in the environment of `qwen4.py`). On Linux with an NVIDIA card one script brings everything, about 34 GB, checks it, and goes on where it was if it is interrupted:

```
tools/get_qwen4.sh
```

By hand it is a folder `qwen4/` with

- `llama/`: a CUDA build of [llama.cpp](https://github.com/ggml-org/llama.cpp/releases) (we use b13841), unpacked, so that there is `llama/llama-b.../llama-server`, and its `cudart` archive beside it
- `model/`: `mmproj-F16.gguf` and both parts of `UD-IQ4_XS` from unsloth/Qwen4-35B-A3B-GGUF, and as `ru-fix.gguf` the Russian-Fix-LoRA by 0xHgageface, without which Chinese and English words slip into its Russian

Then wake her (step 3) and type `/model qwen4` in the console. That starts `qwen4.py`, too (best as a user service named `soulkit-qwen4`). Another folder: the environment variable `QWEN4_HOME`.

**Other models.** In the console F4 › Модели or `/model` lists what there is and changes it while the character is awake: *text to text* (the mind), *image to text* (the eyes), *text to speech* (the voice) and *speech to text* (the hearing). New ones appear by themselves: `ollama pull NAME`, a `.gguf` in [minds/](minds/README.md) (needs the `llama/` folder above), a Qwen3-TTS "Base" folder in `voice/models/`, a Whisper folder in `hearing/models/`. *None* («нет») at the end of each list switches that part off and frees its memory: without a voice the character answers in text, without hearing or eyes it says so. A mind should be able to use tools, or the calculator and other skills are missing.

## 3. Try her in the terminal

    ./start.sh --console

For English: `./start.sh --console --who shoroh_en`. Set `"voice": false` and `"hearing": false` in `config.json` if you have not done step 4 yet. Ctrl+C ends the program: she writes her diary first. `/sleep` only puts her to bed, and Enter wakes her again.

## 4. Voice and hearing

Voice and hearing need Python 3.12, which many systems no longer have. The program `uv` brings one of its own, nothing is installed in the system:

    .venv/bin/pip install uv
    .venv/bin/uv venv --seed --python 3.12 voice/.venv
    .venv/bin/uv venv --seed --python 3.12 hearing/.venv
    voice/.venv/bin/pip install -r voice/requirements.txt
    hearing/.venv/bin/pip install -r hearing/requirements.txt

That is several GB. Then the models:

`tools/get_models.sh voice ears` fills the first and the third of these folders; `big-voice`, `whisper` and `sounds` are the optional ones. By hand:

| Folder | From huggingface.co |
|---|---|
| `voice/models/0.6B-Base` | Qwen/Qwen3-TTS-12Hz-0.6B-Base |
| `voice/models/1.7B-Base` (optional, a larger voice model to choose) | Qwen/Qwen3-TTS-12Hz-1.7B-Base |
| `hearing/models/gigaam-v4-rnnt` | ai-sage/GigaAM-v4, revision 9fe3ebf50c9e0cce5eed60d546938632238b6a96 |
| `hearing/models/NAME` (optional, about a hundred languages; about 1 GB more video memory) | openai/whisper-large-v3-turbo, or any other Whisper in the format of transformers. It finds the speech with a part of GigaAM: keep that folder too |
| `sounds/models/ast-audioset` (optional, for sounds you give her) | MIT/ast-finetuned-audioset-10-10-0.4593, revision f826b80d28226b62986cc218e5cec390b1096902 |

`voice/aloud.py` is told how to say names in `voice/pronounce.json`: add your own.

## 5. Resonite

1. Install [ResoniteModLoader](https://github.com/resonite-modding-group/ResoniteModLoader#installation).
2. Close Resonite and run `python3 tools/install_mcplink.py`. It puts our ready-made McpLink into the mods folder; there is nothing to compile ([more about it](mcplink/README.md)).
3. In Steam: Resonite > Properties > Launch options: `-LoadAssembly Libraries/ResoniteModLoader.dll`
4. Start Resonite, open a world where you may build, and run `./start.sh`. When the console says it is ready, press **F3**.

She appears beside you. Press "Спокойной ночи" / "Good night" on her panel, and she sleeps where she stands: press on her for three seconds, or Enter in the terminal, to wake her. Ctrl+C in the terminal ends the program, and so does «Выключить» under «Метрики» on her panel; while she sleeps, a double click on her body shows that button.

This is the way under your account. For a character who is a user of Resonite, with an account of their own: [own_account/README.md](own_account/README.md). `./start.sh --as host` and `./start.sh --as own` choose for one time, whatever the settings say.

## 6. Make her yours

- `characters/<id>/soul.md`: who she is and what she believes. She was written with much care; change her with the same. `{name}`, `{full_name}`, `{latin}` and `{other_name}` (the name in the other language) are filled in from `character.json`, `{host}` is you.
- `world/ru.md`, `world/en.md`: what she knows about your world. `claude_rules.md`: the same for Claude.
- A new character: `python3 tools/new_character.py wizard Ворчун Grump он` makes a copy of Шорох to begin with, `--check wizard` says what is wrong with its files. How an AI can write it for you: [README](README.md#a-character-of-your-own).
- Another colour or another body: "Her body" in [the manual](docs/manual.md#her-body).
- A character with an account and a computer of their own, for example on a second computer: [own_account/README.md](own_account/README.md).

## Checking

    for t in tests/test_*.py; do .venv/bin/python -B "$t" >/dev/null 2>&1 && echo "ok $t" || echo "FAILED $t"; done

`test_mind.py` and `test_voice.py` need the models. `test_avatar.py` depends on timing and may fail on a busy computer; run it again by itself.
