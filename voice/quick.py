"""Makes Qwen3-TTS fast enough to speak without gaps. Same model, same settings, same result.

For each 0.08 s of sound a small second model picks 15 more codes. The library starts the whole generate() of transformers for that each time, which keeps
one processor core busy and the graphics card waiting: 1.3 s of work for 1 s of speech. This is the same as a plain loop.
"""
import types
import torch
from transformers.cache_utils import DynamicCache


def pick(logits, do_sample, top_k, top_p, temperature):
    """One code for each voice, chosen like generate() does: temperature, then top_k, then top_p."""
    if not do_sample:
        return logits.argmax(-1, keepdim=True)
    logits = logits.float() / temperature
    if top_k:
        logits = logits.masked_fill(logits < logits.topk(min(top_k, logits.shape[-1]))[0][..., -1:], -torch.inf)
    if top_p is not None and top_p < 1:
        s, i = logits.sort(descending=False)
        out = s.softmax(-1).cumsum(-1) <= 1 - top_p
        out[..., -1:] = False
        logits = logits.masked_fill(out.scatter(-1, i, out), -torch.inf)
    return torch.multinomial(logits.softmax(-1), 1)


@torch.inference_mode()
def generate(self, inputs_embeds, max_new_tokens, do_sample=True, top_p=1.0, top_k=50, temperature=.9, **_):
    m, codes, cache = self.model, [], DynamicCache()
    x, at = self.small_to_mtp_projection(inputs_embeds), 0
    if getattr(self, "turns", None) is None or self.turns[0].dtype != x.dtype:  # the positions are the same every time
        self.turns = m.rotary_emb(x, torch.arange(max_new_tokens + 2, device=x.device)[None])
        self.places = torch.arange(max_new_tokens + 2, device=x.device)
        self.mask = torch.ones(2, 2, dtype=torch.bool, device=x.device).tril()[None, None]
    for step in range(max_new_tokens):
        n = x.shape[1]
        turn = tuple(t[:, at:at + n] for t in self.turns)
        for layer in m.layers:
            x = layer(x, attention_mask=self.mask if n > 1 else None, position_ids=self.places[None, at:at + n], past_key_values=cache, use_cache=True,
                      cache_position=self.places[at:at + n], position_embeddings=turn)[0]
        at += n
        code = pick(self.lm_head[step](m.norm(x[:, -1:]))[:, -1], do_sample, top_k, top_p, temperature)
        codes.append(code)
        if step + 1 < max_new_tokens:
            x = self.small_to_mtp_projection(m.codec_embedding[step](code))
    return types.SimpleNamespace(sequences=torch.cat(codes, -1))


def speed_up(tts):
    """tts: a Qwen3TTSModel."""
    p = tts.model.talker.code_predictor
    if p.model.config._attn_implementation != "sdpa":  # the mask above is made for this one
        return False
    p.generate = types.MethodType(generate, p)
    return True
