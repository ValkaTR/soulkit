# What comes from others

The MIT licence of this project covers its own code and texts. These parts have their own terms:

| Part | From | Terms |
|---|---|---|
| the physics of things: `newton/` fetches and builds it when it is first needed, it is not in this copy | [Newton Dynamics 4](https://github.com/JulioJerez/newton-dynamics) by Julio Jerez | zlib |
| `games/dnd/` (numbers and names) | System Reference Document 5.2.1 by Wizards of the Coast LLC | CC BY 4.0, the full notice is in [games/README.md](games/README.md) |
| `games/red/` | unofficial content for Cyberpunk RED; no numbers from the book are included | Homebrew Content Policy of R. Talsorian Games, see [games/README.md](games/README.md) |
| `places/towns.tsv.gz` | [GeoNames](https://www.geonames.org), shortened | CC BY 4.0 |
| `places/countries.json` (Russian names) | Debian iso-codes | LGPL 2.1 or later |
| `radio/prefixes.tsv` | the ITU table, by way of Wikipedia's "ITU prefix" | CC BY-SA 4.0 |
| `nuclides.json` | half-lives from the IAEA LiveChart of Nuclides | data of the IAEA; name the source |
| `fonts/` | DejaVu, Computer Modern Unicode, Latin Modern Math | free font licences, beside the fonts |
| `characters/shoroh_ru/body/` | the avatar "Hobkin" by Hobbert, reworked for Resonite by dfgHiatus, repainted and animated here | **free, never for sale**, not MIT: see [the note there](characters/shoroh_ru/body/README.md) |
| `mcplink/McpLink.dll`, `mcplink/soulkit.patch` | the mod, built with our changes, and the changes: [McpLink](https://github.com/Maurdekye/mcplink) by Maurdekye | MIT, see `mcplink/LICENSE` |

Not included, downloaded by you under their own licences: the language models (Qwen), Qwen3-TTS, GigaAM v4, the AST sound tagger, ResoniteModLoader.

The voices in `characters/shoroh_ru/voice_she.wav` and `voice_he.wav` were invented with Qwen3-TTS VoiceDesign from a description (`voice/design.py`). They are not recordings of real people.

The sounds of teleporting in `effects/` were computed by `tools/teleport_sounds.py`. They are ours and under the same licence as the code.

Not included because they are not ours to give: the questions of the Estonian radio exam ([ERAÜ](https://www.erau.ee)). The page for them in the notes (F4) is there but empty: write your own into `radio/exam/`, the files tell how.

Resonite is made by Yellow Dog Man Studios. This project is not affiliated with any of the above.
