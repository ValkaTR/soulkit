"""The tongue of the искины: short chirps between 2 and 5 kHz that carry text, like an old modem, only mousier. say() makes the sound, read() finds the words again in any recording where it can be heard, also in the noise of a world.

Sixteen tones, each half a byte, 40 ms long. Before the words come eight tones that are always the same, by which read() finds them, then the length; after them a checksum, so that nobody reads what was not said. It hides nothing from anybody: whoever has this program can read it."""
import sys, zlib

import numpy as np

import synth

LOW, STEP, LONG = 2000, 200, .04  # Hz of the first tone, Hz to the next, seconds of one
CALL = 0, 15, 3, 12, 0, 15, 7, 8
MOST = 160  # letters in one message
HEARD = 16000  # samples a second that read() works with
TABLES = "cp1251", "utf-8"  # one byte for a letter, if that is enough


def packed(text):
    which = 0 if fits(text) else 1
    b = text.encode(TABLES[which])[:254]
    if which:
        b = b.decode("utf-8", "ignore").encode()
    body = bytes([len(b), which]) + b
    return body + (zlib.crc32(body) & 0xffff).to_bytes(2, "big")


def fits(text):
    try:
        text.encode(TABLES[0])
        return True
    except UnicodeEncodeError:
        return False


def say(text):
    """The sound of it."""
    text = " ".join(text.split())[:MOST]
    marks = [*CALL, *(h for b in packed(text) for h in (b >> 4, b & 15))]
    n = round(LONG * synth.RATE)
    t = np.arange(n) / synth.RATE
    soft = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * .12))
    bend = 2 * np.pi * 18 * LONG / np.pi * np.sin(np.pi * t / LONG) / 2  # each chirp rises and falls a little
    return synth.level(np.concatenate([np.sin(2 * np.pi * (LOW + STEP * m) * t + bend) * soft for m in marks]), .9)


def read(x, rate=HEARD, sums=None):
    """All messages in this recording (an array at this rate), in their order. sums: a list that gets (words, checksum counted here, checksum that came with them, second at which the call begins) of each, also of those that do not agree."""
    n, hop = round(LONG * rate * .75), max(1, round(.004 * rate))
    if len(x) < LONG * rate * 16:
        return []
    k = np.arange(n) / rate
    wave = np.exp(-2j * np.pi * (LOW + STEP * np.arange(16))[:, None] * k) * np.hanning(n)
    starts = np.arange(0, len(x) - n, hop)
    power = np.empty((len(starts), 16), np.float32)
    for i in range(0, len(starts), 4000):
        part = np.lib.stride_tricks.sliding_window_view(x, n)[starts[i:i + 4000]]
        power[i:i + 4000] = abs(part @ wave.T) ** 2
    share = power / (power.sum(1, keepdims=True) + 1e-9)
    at = lambda begin, symbol: np.minimum(np.round((begin * hop + symbol * LONG * rate) / hop).astype(int), len(starts) - 1)
    first = np.arange(len(starts))
    score = sum(share[at(first, i), m] for i, m in enumerate(CALL)) / len(CALL)
    out, free = [], 0
    for b in np.flatnonzero(score > .45):
        if b < free or score[b] < score[max(0, b - 4):b + 5].max():
            continue
        def byte(i):
            a, z = (int(power[at(b, len(CALL) + 2 * i + j)].argmax()) for j in (0, 1))
            return a << 4 | z
        long = byte(0)
        ends = b + (len(CALL) + 2 * (long + 4)) * LONG * rate / hop
        if ends > len(starts) + 2 * LONG * rate / hop:
            continue
        got = bytes(byte(i) for i in range(long + 4))
        counted, came = zlib.crc32(got[:-2]) & 0xffff, int.from_bytes(got[-2:], "big")
        if sums is not None:
            sums.append((" ".join("".join(c if c.isprintable() else "?" for c in got[2:-2].decode(TABLES[got[1] % len(TABLES)], "replace")).split()), counted, came, b * hop / rate))
        if counted == came and got[1] < len(TABLES):
            try:
                out.append(" ".join("".join(c for c in got[2:-2].decode(TABLES[got[1]]) if c.isprintable()).split()))
                free = ends - 4
            except UnicodeDecodeError:
                pass
    return out


def heard(file, sums=None):
    """The messages in a sound file. sums: as in read()."""
    import subprocess
    p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe", "-i", str(file), "-map", "0:a:0", "-t", "180", "-ac", "1", "-ar", str(HEARD), "-f", "f32le", "-"], capture_output=True, timeout=60, check=True)
    return read(np.frombuffer(p.stdout, np.float32), sums=sums)


if __name__ == "__main__":
    print("\n".join(heard(sys.argv[1])) or "-")
