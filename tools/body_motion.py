#!/usr/bin/env python3
"""Makes a body's movements: idle.animx (standing, breathing, tail), talk.animx (hands while she speaks), wave_left.animx, wave_right.animx, sniff.animx and walk.animx, beside the skeleton.json they are made for.  Needs numpy.

  body_motion.py [FOLDER]    where a skeleton.json is; usually the first of characters/*/body

A pose is written in plain directions of her body, x to her right, y up, z forward: how far each bone turns away from the T-pose in skeleton.json.
All clips move the same bones in the same order (BONES, the hips, LEGS), so one Animator can change between them. LEGS came later: a saved avatar does not have them in its Animator, so live.py adds them there, see body.Body.limber. AnimX: https://wiki.resonite.com/AnimX
"""
import json, math, pathlib, struct, sys
import numpy as np

NAMED = [p for p in map(pathlib.Path, sys.argv[1:2]) if (p / "skeleton.json").exists()]
BODY = (NAMED or [p.parent for p in sorted(pathlib.Path(__file__).resolve().parents[1].glob("characters/*/body/skeleton.json"))])[0]
FPS = 20
SKELETON = json.loads((BODY / "skeleton.json").read_text())
FINGERS = [n for f in ("I", "M", "Ri", "Li", "T") for k in (1, 2, 3) if f"{(n := f'{f}_{k}')}_L" in SKELETON]  # some have four fingers
TAIL = {"tailroot": 0, "tail1": -6, "tail2": 10, "tail3": 30, "tail3.001": 32, "tail3.002": 30, "tail4": 22, "tail4.002": 10, "tail4.001": -4, "tail5": -14}  # how much each piece bends up
if "Tail - Wag" in SKELETON:
    TAIL = {"Tail - Wag": 4}  # a tail that swings by itself needs to be moved at its root only
BONES = ["Hips", "Spine", "Chest", "Neck", "Head", *TAIL] + [f"{s} {b}" for s in ("Left", "Right") for b in ("shoulder", "arm", "elbow", "wrist")] + \
        [f"Digi {b} {s}" for s in ("Left", "Right") for b in ("Leg", "Foot")] + [f"{f}_{s}" for s in "LR" for f in FINGERS]
LEGS = [f"Digi Knee {s}" for s in ("Left", "Right")]


def matrix(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def quat(m):
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0], [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)]]) / 3
    return np.linalg.eigh(k)[1][:, -1]


def turn(axis, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def upright(name):
    """How a bone is turned in the T-pose, in her body's directions."""
    b = SKELETON[name]
    return (upright(b["parent"]) if b["parent"] in SKELETON else np.eye(3)) @ matrix(b["rotation"])


REST = {n: upright(n) for n in SKELETON}


def local(name, away):
    """The value for the bone's own slot, for a turn away from the T-pose."""
    return quat(REST[SKELETON[name]["parent"]].T @ away @ REST[name])


# --- the poses

ARM = dict(down=74, fwd=4, elbow=16, palm=0, wrist=0, bend=0, curl=22, up=0, lift=0)  # degrees; palm: -90 turns it up, wrist: hand up or down, bend: sideways, lift: the forearm raised to her side


def arm(side, p):
    s = 1 if side == "Left" else -1
    return {f"{side} shoulder": turn("z", -s * p["up"]), f"{side} arm": turn("x", -p["fwd"]) @ turn("z", s * p["down"]),
            f"{side} elbow": turn("z", -s * p["lift"]) @ turn("y", s * p["elbow"]) @ turn("x", p["palm"]), f"{side} wrist": turn("z", s * p["wrist"]) @ turn("y", s * p["bend"]),
            **{f"{f}_{side[0]}": turn("z", s * p["curl"] * (.75 if f[0] == "I" else 1)) if f[0] != "T" else turn("y", s * p["curl"] * .3) for f in FINGERS}}


def pose(left, right, knees=(0, 0), stride=(0, 0), feet=(0, 0), sway=0, breath=0, lean=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), tail=lambda k: (0, 0)):
    """sway: her weight to the right, in hundredths of her size; lean, neck, head: nod forward, turn to her left, tilt. stride, knees, feet: how far back the left and right leg, the shin and the foot are turned."""
    tilt = lambda a: turn("y", -a[1]) @ turn("x", a[0]) @ turn("z", a[2])
    leg = math.degrees(math.atan2(sway, 80))
    legs = {f"Digi {b} {s}": turn("z", -leg if b == "Leg" else leg) @ turn("x", (stride if b == "Leg" else feet)[k]) for k, s in enumerate(("Left", "Right")) for b in ("Leg", "Foot")}
    legs.update({b: turn("x", knees[k]) for k, b in enumerate(LEGS)})
    return {"Hips": np.eye(3), "Spine": tilt(lean) @ turn("z", sway * .9), "Chest": turn("x", -1.3 * breath) @ turn("z", -sway * .6), "Neck": tilt(neck), "Head": tilt(head),
            **{b: turn("y", tail(k)[0]) @ turn("x", up + tail(k)[1]) for k, (b, up) in enumerate(TAIL.items())}, **legs, **arm("Left", {**ARM, **left}), **arm("Right", {**ARM, **right})}


def smooth(keys, t, length):
    """A soft closed curve through [(time, {name: value})]: everything not named rests at its usual value."""
    times = [k for k, _ in keys]
    i = max(k for k in range(len(times)) if times[k] <= t)
    at = lambda k: (times[k % len(keys)] + length * (k // len(keys)), keys[k % len(keys)][1])
    (t0, a), (t1, b), (t2, c), (t3, d) = at(i - 1), at(i), at(i + 1), at(i + 2)
    u, out = (t - t1) / (t2 - t1), {}
    for n in {*a, *b, *c, *d}:
        p0, p1, p2, p3 = (x.get(n, ARM[n] if n in ARM else 0) for x in (a, b, c, d))
        m1, m2 = ((p2 - p0) / (t2 - t0) * (t2 - t1) * .6, (p3 - p1) / (t3 - t1) * (t2 - t1) * .6)
        out[n] = (2 * u**3 - 3 * u**2 + 1) * p1 + (u**3 - 2 * u**2 + u) * m1 + (3 * u**2 - 2 * u**3) * p2 + (u**3 - u**2) * m2
    return out


def wave(t, length, times, shift=0):
    """A sine that closes exactly at the end of the clip."""
    return math.sin(2 * math.pi * (times * t / length + shift))


SWING = 5 if len(TAIL) > 1 else 16


def base(t, n):
    """What her body does all the time, whatever the hands do."""
    return dict(sway=2.2 * wave(t, n, 1) + .5 * wave(t, n, 3, .2), breath=wave(t, n, round(n / 4)), tail=lambda k: (8 + SWING * wave(t, n, 3, -.07 * k), 2.5 * wave(t, n, 2, .3 - .06 * k)))  # it curls to her side, and a slow wave runs along it


def idle(t, n):
    b, slow = base(t, n), wave(t, n, 2, .1)
    return pose(dict(fwd=4 + 2 * slow, elbow=17 + 2 * b["breath"], curl=22 + 4 * slow, down=74 - .8 * b["breath"]), dict(fwd=5 - 2 * slow, elbow=20 + 2 * b["breath"], curl=26 - 4 * slow, down=74 - .8 * b["breath"]),
                neck=(1 + b["breath"], 5 * wave(t, n, 1, .3), 0), head=(1.5 * wave(t, n, 2, .6), 6 * wave(t, n, 1, .35), 3 * wave(t, n, 3, .15)), **b)


# talking: an open hand, both hands, a hand to the chest, counting off, "who knows?"
OPEN = dict(down=62, fwd=22, elbow=88, palm=-62, wrist=-8, curl=8)
SMALL = dict(down=70, fwd=12, elbow=66, palm=-30, curl=16)
WIDE = dict(down=50, fwd=20, elbow=74, palm=-78, wrist=-14, curl=4)
CHEST = dict(down=62, fwd=26, elbow=122, palm=8, bend=6, curl=12)
POINT = dict(down=64, fwd=34, elbow=82, palm=-12, wrist=6, curl=30)
LOW = dict(down=72, fwd=8, elbow=34, curl=20)
SHRUG = dict(down=58, fwd=14, elbow=96, palm=-88, wrist=-18, curl=4, up=9)
TALK = [  # time, left hand, right hand, head (nod, turn, tilt)
    (0, LOW, OPEN, (2, -4, 3)), (.7, LOW, {**OPEN, "elbow": 74, "fwd": 27}, (6, -4, 2)), (1.3, SMALL, {**OPEN, "elbow": 92}, (1, -2, 2)), (2.2, OPEN, OPEN, (0, 4, -3)),
    (2.9, {**OPEN, "elbow": 72, "fwd": 28}, {**OPEN, "elbow": 72, "fwd": 28}, (7, 3, -2)), (3.7, WIDE, WIDE, (-2, 0, 0)), (4.6, {**WIDE, "down": 46}, {**WIDE, "down": 55}, (2, 6, 4)),
    (5.5, SMALL, CHEST, (4, 5, 6)), (6.6, LOW, CHEST, (6, 0, 5)), (7.5, OPEN, LOW, (0, 6, -4)), (8.1, {**OPEN, "elbow": 72, "fwd": 28}, LOW, (6, 5, -3)), (8.8, {**OPEN, "elbow": 94}, SMALL, (1, 4, -4)),
    (9.6, SMALL, POINT, (3, -5, 0)), (10.1, SMALL, {**POINT, "elbow": 68}, (7, -5, 0)), (10.6, SMALL, POINT, (2, -4, 1)), (11.1, SMALL, {**POINT, "elbow": 66}, (7, -4, 2)),
    (12.1, SHRUG, SHRUG, (-3, 0, 9)), (13.0, {**SHRUG, "down": 55}, {**SHRUG, "down": 55}, (-2, 2, 10)), (14.0, OPEN, SMALL, (4, 3, -2)), (14.9, LOW, SMALL, (3, 0, 0))]


def talk(t, n):
    b = base(t, n)
    left, right, head = (smooth([(k[0], k[i]) for k in KEYS], t, n) for i in (1, 2, 3))
    h = [head["nod"], head["turn"], head["tilt"]]
    return pose(left, right, neck=(h[0] * .3, h[1] * .4, h[2] * .3), head=(h[0] * .8, h[1] * .8, h[2] * .8), lean=(1.5 + .25 * h[0], 0, 0), **b)


KEYS = [(t, l, r, dict(zip(("nod", "turn", "tilt"), h))) for t, l, r, h in TALK]


HIGH = dict(down=28, fwd=14, elbow=12, palm=-82, curl=5, lift=112)
QUIET = dict(down=74, fwd=5, elbow=18, curl=24)


def waving(side):
    """The paw beside the head, open, to and fro; the head a little to that side, and a happy tail."""
    def at(t, n):
        b, swing, k = base(t, n), wave(t, n, 7), 1 if side == "Left" else -1
        up = {**HIGH, "lift": HIGH["lift"] + 20 * swing, "bend": 0, "wrist": 0}
        arms = (up, QUIET) if side == "Left" else (QUIET, up)
        return pose(*arms, neck=(0, 0, 0), head=(-2 + wave(t, n, 1), 3 * k, -k * (6 + 1.5 * swing)), lean=(0, 0, 0), **b)
    return at


def sniff(t, n):
    """Bent forward a little, the nose going quickly up and down, first to one side and then to the other."""
    b, nose, side = base(t, n), wave(t, n, 14), wave(t, n, 2)
    small = dict(down=66, fwd=16, elbow=78, palm=-10, curl=34)
    return pose(small, small, lean=(13, 0, 0), neck=(9 + 2 * nose, 5 * side, 0), head=(3 + 5 * nose, 9 * side, 5 * side), **b)


THIGH, SHIN = 25, 46  # degrees at most


def walk(t, n):
    """Two steps a second. A leg goes back on the ground and comes forward lifted, the arms against it."""
    legs = [2 * math.pi * (t + half) for half in (0, .5)]
    stride = [-7 - THIGH * math.cos(a) for a in legs]
    knees = [6 + SHIN * max(0, -math.sin(a - .25)) ** 1.5 for a in legs]
    feet = [-.75 * (s + k) + 10 * max(0, -math.sin(a + .9)) for s, k, a in zip(stride, knees, legs)]
    b, swing = base(t, n), math.cos(legs[0])
    arms = [dict(down=72, fwd=4 - 20 * swing * side, elbow=26 - 8 * swing * side, curl=26) for side in (1, -1)]
    return pose(*arms, stride=stride, knees=knees, feet=feet, lean=(4, 3 * swing, 0), neck=(-2, -2 * swing, 0), head=(-1, 0, 1.5 * swing), **b)


def soles(p):
    """How high the lower one of her feet is in this pose, in hundredths of her size, counted from the hips."""
    there = {}
    def at(n):
        if n not in there:
            b = SKELETON[n]
            r, o = at(b["parent"]) if b["parent"] in SKELETON else (np.eye(3), np.zeros(3))
            there[n] = r @ matrix(local(n, p[n]) if n in p else b["rotation"]), o + r @ np.array(b["position"])
        return there[n]
    toes = [next(k for k in (f"Digi Toes {s}", f"Digi Foot {s}") if k in SKELETON) for s in ("Left", "Right")]
    return min(at(k)[1][1] for k in toes) * 100 / SKELETON["Hips"].get("unit", 1)


def sinks(t):
    """How much lower the hips are while the legs are apart: so much that one foot is always on the ground."""
    return soles(pose({}, {})) - soles(walk(t, 4.0))


# --- the file

def varint(n):
    out = b""
    while n > 127:
        out, n = out + bytes([n & 127 | 128]), n >> 7
    return out + bytes([n])


def text(s):
    return varint(len(s.encode())) + s.encode()


def animx(name, length, at, low=lambda t: 0):
    """A Raw track for each bone's rotation, one for the place of the hips, and those of LEGS."""
    frames = round(length * FPS)
    poses = [at(i / FPS % length, length) for i in range(frames + 1)]
    out = text("AnimX") + struct.pack("<i", 1) + varint(len(BONES) + 1 + len(LEGS)) + struct.pack("<f", length) + text(name) + b"\0"
    def turns(b):
        track, last = [], None
        for p in poses:
            q = local(b, p[b])
            last = -q if last is not None and q @ last < 0 else q
            track.append(last)
        return bytes([0, 25]) + text(SKELETON[b].get("name", b)) + text("Rotation") + varint(frames + 1) + struct.pack("<f", 1 / FPS) + np.array(track, "<f4").tobytes()
    out += b"".join(map(turns, BONES))
    hips, unit = np.array(SKELETON["Hips"]["position"]), SKELETON["Hips"].get("unit", 1) / 100  # unit: how much of the skeleton makes a metre
    place = [hips + REST["Armature"].T @ np.array([base(i / FPS % length, length)["sway"] * unit, low(i / FPS % length) * unit, 0]) for i in range(frames + 1)]
    out += bytes([0, 23]) + text("Hips") + text("Position") + varint(frames + 1) + struct.pack("<f", 1 / FPS) + np.array(place, "<f4").tobytes()
    out += b"".join(map(turns, LEGS))
    (BODY / f"{name}.animx").write_bytes(out)
    print(name, f"{length} s, {len(out) // 1024} KB")


if __name__ == "__main__":
    animx("idle", 16.0, idle)
    animx("talk", 16.0, talk)
    animx("wave_left", 4.0, waving("Left"))
    animx("wave_right", 4.0, waving("Right"))
    animx("sniff", 4.0, sniff)
    animx("walk", 4.0, walk, sinks)
