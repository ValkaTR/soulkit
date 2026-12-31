"""The same voice program with a faster engine, for a computer with a slow processor or a small graphics card. config.json, "voice_engine": "fast".

faster-qwen3-tts lets the graphics card replay a recorded chain of jobs, so that the processor need not hand them over one by one. And it takes little memory: what is needed only at the start, and the big table of words, lie in the ordinary memory.
It needs other versions of some packages, which stand in voice/faster/ and not in voice/.venv:  pip install --target voice/faster faster-qwen3-tts==0.5.4 qwen-tts-hf transformers==5.15.1 tokenizers==0.22.2 (without torch)"""
import gc, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "faster"))
os.environ.setdefault("PYTORCH_ALLOC_CONF", "expandable_segments:True")
import server, torch
from faster_qwen3_tts import FasterQwen3TTS

LONG = 1024  # steps there is room for: the sample of the voice and one sentence


class Shelf(torch.nn.Module):
    """A table that stays in the ordinary memory; only the rows asked for travel to the card."""

    def __init__(self, table):
        super().__init__()
        self.table = [table.to("cpu")]  # in a list, so that .to("cuda") does not carry it back

    @property
    def weight(self):
        return self.table[0].weight

    def forward(self, i):
        return self.table[0](i.to("cpu")).to(i.device)


class Voice:
    @classmethod
    def from_pretrained(cls, where, device_map=None, dtype=torch.bfloat16):
        v = cls()
        v.f = FasterQwen3TTS.from_pretrained(where, device="cuda", dtype=dtype, max_seq_len=LONG)
        return v

    def create_voice_clone_prompt(self, ref_audio, ref_text):
        b = self.f.model
        p = b.create_voice_clone_prompt(ref_audio=ref_audio, ref_text=ref_text)
        self.words, m = ref_text, b.model
        tok = m.speech_tokenizer
        m.speaker_encoder.to("cpu")
        getattr(tok, "model", tok).encoder.to("cpu")
        m.talker.model.text_embedding = Shelf(m.talker.model.text_embedding)
        gc.collect()
        torch.cuda.empty_cache()
        return p

    def generate_voice_clone(self, text, language, voice_clone_prompt, max_new_tokens, temperature):
        return self.f.generate_voice_clone(text=text, language=language, ref_text=self.words, voice_clone_prompt=voice_clone_prompt, max_new_tokens=max_new_tokens, temperature=temperature)


server.Qwen3TTSModel = Voice
server.quick.speed_up = lambda m: True
if __name__ == "__main__":
    server.main()
