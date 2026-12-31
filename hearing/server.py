"""Soul's hearing: speech to text, entirely on this PC.  server.py [folder of the model]
Two kinds of models: GigaAM (v4, Russian and English, the usual one) and Whisper in the format of transformers (any size, about a hundred languages).
Reads one JSON request per line {"wav"} and answers {"text", "seconds", "speech"} or {"error"}.
"speech" is how many seconds of speech were found; without any, "text" is empty (silence, noise, music)."""
import importlib.util, json, os, pathlib, re, sys, tempfile
answers = os.fdopen(os.dup(1), "w", buffering=1)
os.dup2(2, 1)  # libraries print to stdout; keep the answers clean
os.environ["HF_HUB_OFFLINE"] = "1"
import soundfile as sf, torch

# revision 9fe3ebf50c9e0cce5eed60d546938632238b6a96 of huggingface.co/ai-sage/GigaAM-v4; its code was read before use
USUAL = pathlib.Path(__file__).resolve().parent / "models/gigaam-v4-rnnt"
RATE = 16000
# Whisper has learned from subtitles: where nobody speaks it writes what stands there
PHANTOM = re.compile(r"\W*(?:продолжение следует|субтитры \w+(?: \w+)?|редактор субтитров.*|спасибо за (?:просмотр|внимание)|подписывайтесь(?: на (?:наш |мой )?канал)?|thank(?:s| you)(?: (?:so|very) much)? for watching|subtitles by .*|please subscribe.*)\W*", re.I)


def gigaam(folder, card):
    """Its folder brings its own program along, so only one whose code somebody has read belongs in there."""
    from transformers import AutoModel
    m = AutoModel.from_pretrained(str(folder), trust_remote_code=True, device="cuda" if card else "cpu", fp16_encoder=card).eval()

    def hear(wav):
        # the long form looks for speech first, so noise is not turned into words
        parts = m.transcribe_longform(wav)["e2e"]
        return " ".join(parts.text.split()), sum(s.end - s.start for s in parts)
    return hear


def finder(card):
    """What cuts a recording into pieces of speech, [(sound, seconds)]: the part of the usual model that does it there, for Whisper invents words where nobody speaks. Without that model the whole recording counts as speech."""
    if not (USUAL / "vad.safetensors").exists():
        import torchaudio

        def pieces(wav):
            x, rate = sf.read(wav, dtype="float32", always_2d=True)
            x = torchaudio.functional.resample(torch.from_numpy(x.mean(1)), rate, RATE)
            return [(p, len(p) / RATE) for p in x.split(30 * RATE) if p.abs().max() > .003]
        return pieces
    spec = importlib.util.spec_from_file_location("gigaam_parts", USUAL / "modeling_gigaam.py")
    g = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    vad = g._load_vad_from_assets(USUAL / "vad.safetensors", USUAL / "vad_config.json", "cuda" if card else "cpu")

    def pieces(wav):
        with torch.inference_mode():
            sounds, when = g._segment_audio_file(wav, RATE, vad=vad)
        return [(x.cpu().float(), end - start) for x, (start, end) in zip(sounds, when)]
    return pieces


def whisper(folder, card):
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    kind = torch.float16 if card else torch.float32
    m = WhisperForConditionalGeneration.from_pretrained(str(folder), dtype=kind).to("cuda" if card else "cpu").eval()
    p, pieces = WhisperProcessor.from_pretrained(str(folder)), finder(card)

    def hear(wav):
        words, speech = [], 0
        for x, seconds in pieces(wav):
            i = p(x.numpy(), sampling_rate=RATE, return_tensors="pt", return_attention_mask=True)
            with torch.inference_mode():
                out = m.generate(i.input_features.to(m.device, kind), attention_mask=i.attention_mask.to(m.device), task="transcribe", return_timestamps=True,
                                 no_speech_threshold=.6, logprob_threshold=-1.0, compression_ratio_threshold=2.4, temperature=(0.0, .2, .4, .6))
            text = " ".join(p.batch_decode(out, skip_special_tokens=True)[0].split())
            if re.search(r"\w", text) and not PHANTOM.fullmatch(text):
                words.append(text)
                speech += seconds
        return " ".join(words), speech
    return hear


def main():
    folder = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else USUAL
    card = torch.cuda.is_available()  # listen.py hides it where there is no room
    if not card:
        torch.set_num_threads(max(2, (os.cpu_count() or 4) - 2))
    kind = (json.loads((folder / "config.json").read_text()).get("architectures") or [""])[0]
    hear = (gigaam if kind.startswith("GigaAM") else whisper)(folder, card)
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:  # warm up: the first call takes 2.5 s instead of 0.1
        sf.write(f.name, torch.randn(48000 * 3).numpy() * .05, 48000)
        hear(f.name)
        hear(f.name)
    print(json.dumps({"ready": True}), file=answers)
    for line in sys.stdin:
        try:
            wav = json.loads(line)["wav"]
            text, speech = hear(wav)
            print(json.dumps({"text": text, "speech": round(speech, 2), "seconds": round(sf.info(wav).duration, 2)}, ensure_ascii=False), file=answers)
        except Exception as e:  # one bad recording must not make her deaf
            torch.cuda.empty_cache()
            print(json.dumps({"error": repr(e)[:300]}), file=answers)


if __name__ == "__main__":
    main()
