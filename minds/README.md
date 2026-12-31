# Language models of your own

Put a model here and it is in the list the next time you open it: F4 › Модели, or `/модель` in the console. Nothing has to be written anywhere.

- a file `Name.gguf`, or
- a folder `Name/` with the `.gguf` (all its parts, if it is split). A `mmproj*.gguf` beside it gives the model eyes; a small `*lora*.gguf` or `*fix*.gguf` beside it is laid over it.

They run in llama.cpp, see "The mind" in SETUP.md. Models you have in Ollama are in the list by themselves, there is no need to copy them.

Voices go into `voice/models/`: Qwen3-TTS of the kind "Base", a folder for each. Hearing goes into `hearing/models/`: GigaAM or Whisper (the format of transformers, with `config.json` and `model.safetensors`), a folder for each. A GigaAM folder brings program code along that is run: take it only from its makers.
