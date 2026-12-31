"""Draws ProtoFlux as a scheme that people can read: signals run from left to right in columns, wires cross as little as can be, constants stand beside what uses them, every group has a place of its own.

Only arithmetic, nothing of Resonite here. The unit is the pixel of a node's window (0.0009375 m), x to the right, y up. A box is {"w", "h", "ins": [y...], "outs": [y...]}: its size and the height of its connectors, seen from its middle. A wire is (from, which out, to, which in)."""
import random

UNIT = .0009375
GAP_X, GAP_Y, THIN = 144, 28, 16  # between columns, between nodes, beside a wire that passes
BEND = 128  # how far a wire of Resonite runs straight out of a connector
RELAY = {"w": 32, "h": 32, "ins": [0], "outs": [0]}


def curve(a, b, n=24):
    """The points of a wire."""
    (x0, y0), (x3, y3) = a, b
    x1, x2 = x0 + BEND, x3 - BEND
    out = []
    for i in range(n + 1):
        t = i / n
        k = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((k[0] * x0 + k[1] * x1 + k[2] * x2 + k[3] * x3, k[0] * y0 + k[1] * y0 + k[2] * y3 + k[3] * y3))
    return out


def layers(ids, edges):
    """The column of each, and the edges that would run backwards."""
    after = {i: [] for i in ids}
    for a, b in edges:
        after[a].append(b)
    state, back, order = {}, set(), []
    entered = {b for _, b in edges}
    for start in sorted(ids, key=lambda i: i in entered):  # beginnings first, so that a loop is cut where it closes
        stack = [(start, iter(after[start]))] if start not in state else []
        if stack:
            state[start] = 1
        while stack:
            i, rest = stack[-1]
            j = next(rest, None)
            if j is None:
                state[i] = 2
                order.append(i)
                stack.pop()
            elif state.get(j) == 1:
                back.add((i, j))
            elif j not in state:
                state[j] = 1
                stack.append((j, iter(after[j])))
    fore = {(a, b) for a, b in edges if (a, b) not in back}
    into, out = {i: [] for i in ids}, {i: [] for i in ids}
    for a, b in sorted(fore, key=str):
        into[b].append(a)
        out[a].append(b)
    at = {}
    for i in reversed(order):
        at[i] = max((at[a] + 1 for a in into[i]), default=0)
    for _ in range(8):  # what has more wires to the right than to the left moves there: constants come to stand beside what uses them
        for i in order:
            if out[i] and len(out[i]) > len(into[i]):
                at[i] = max(at[i], min(at[b] for b in out[i]) - 1)
    low = min(at.values(), default=0)
    return {i: v - low for i, v in at.items()}, back


def crossings(wires):
    """wires between two columns as (left height, right height)."""
    w = sorted(wires)
    return sum(1 for n, a in enumerate(w) for b in w[n + 1:] if a[0] < b[0] and a[1] > b[1])


def settle(want, high, apart):
    """Heights as near to the wanted ones as the order (top down) and the distances allow."""
    off, blocks = 0, []
    for k, (y, weight) in enumerate(want):
        if k:
            off += (high[k - 1] + high[k]) / 2 + apart[k - 1]
        blocks.append([-(y + off) * weight, weight, 1])  # turned over: growing downwards
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] >= blocks[-1][0] / blocks[-1][1]:
            s, v, n = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += v
            blocks[-1][2] += n
    flat = [-s / v for s, v, n in blocks for _ in range(n)]
    out, off = [], 0
    for k, y in enumerate(flat):
        if k:
            off += (high[k - 1] + high[k]) / 2 + apart[k - 1]
        out.append(y - off)
    return out


def arrange(boxes, wires, first=(), last=(), gap=GAP_X, tries=12):
    """Places for boxes: {id: (x, y)}, and for every wire the bends it can take: {wire: [bend...]}, bends placed too, and {id: (from, to)}, how far each could slide in its column. first, last: boxes for the left and the right edge."""
    if not boxes:
        return {}, {}, {}
    ids = list(boxes)
    at, back = layers(ids, [(a, b) for a, _, b, _ in wires if a != b])
    for i in first:
        at[i] = min(at.values()) - (any(at[j] == min(at.values()) for j in ids if j not in first))
    if first:
        low = min(at[i] for i in first)
        at.update({i: low for i in first})
    if last:
        high = max([at[i] for i in ids if i not in last] or [0]) + 1
        at.update({i: high for i in last})
    low = min(at.values())
    at = {i: v - low for i, v in at.items()}
    box, via, seg = dict(boxes), {}, set()
    for w in wires:
        a, p, b, q = w
        via[w] = []
        if a == b or (a, b) in back or at[a] >= at[b]:
            continue
        was = (a, p)
        for l in range(at[a] + 1, at[b]):
            d = ("bend", a, p, l)
            if d not in box:
                box[d] = RELAY
                at[d] = l
            via[w].append(d)
            seg.add((*was, d, 0))
            was = (d, 0)
        seg.add((*was, b, q))
    seg = sorted(seg, key=str)
    cols = [[] for _ in range(max(at.values()) + 1)]
    for i in box:
        cols[at[i]].append(i)
    left, right = {i: [] for i in box}, {i: [] for i in box}
    for a, p, b, q in seg:
        right[a].append((p, b, q))
        left[b].append((a, p, q))
    out_y = lambda i, p: (box[i]["outs"] or [0])[min(p, len(box[i]["outs"] or [0]) - 1)]
    in_y = lambda i, q: (box[i]["ins"] or [0])[min(q, len(box[i]["ins"] or [0]) - 1)]
    rank = {}

    def number():
        for c in cols:
            y = 0
            for i in c:
                y -= box[i]["h"] / 2
                rank[i] = y
                y -= box[i]["h"] / 2 + THIN

    between = [[s for s in seg if at[s[0]] == l] for l in range(len(cols))]
    knots = lambda: sum(crossings([(rank[a] + out_y(a, p), rank[b] + in_y(b, q)) for a, p, b, q in part]) for part in between)

    def sweep():
        for turn in range(10):
            for l in (range(1, len(cols)) if turn % 2 == 0 else range(len(cols) - 2, -1, -1)):
                def mean(i):
                    ys = [rank[a] + out_y(a, p) - in_y(i, q) for a, p, q in left[i]] if turn % 2 == 0 else [rank[b] + in_y(b, q) - out_y(i, p) for p, b, q in right[i]]
                    return sum(ys) / len(ys) if ys else rank[i]
                cols[l].sort(key=lambda i: -mean(i))
                number()
            yield

    best, kept = None, None
    dice = random.Random(7)  # the same scheme always looks the same
    for t in range(tries):
        if t:
            for c in cols:
                dice.shuffle(c)
        number()
        for _ in sweep():
            n = knots()
            if best is None or n < best:
                best, kept = n, [list(c) for c in cols]
        if best == 0:
            break
    cols = kept
    number()
    for better in range(6):  # neighbours change places when that undoes a knot
        moved = False
        for c in cols:
            for k in range(len(c) - 1):
                c[k], c[k + 1] = c[k + 1], c[k]
                number()
                n = knots()
                if n < best:
                    best, moved = n, True
                else:
                    c[k], c[k + 1] = c[k + 1], c[k]
        number()
        if not moved:
            break
    y = dict(rank)
    bend = lambda i: isinstance(i, tuple) and i[0] == "bend"
    for turn in range(60):
        for l in (range(len(cols)) if turn % 2 == 0 else range(len(cols) - 1, -1, -1)):
            c, want = cols[l], []
            for i in c:
                ys = [(y[a] + out_y(a, p) - in_y(i, q), 4 if bend(a) and bend(i) else 1) for a, p, q in left[i]] + [(y[b] + in_y(b, q) - out_y(i, p), 4 if bend(b) and bend(i) else 1) for p, b, q in right[i]]
                v = sum(k for _, k in ys)
                want.append((sum(a * k for a, k in ys) / v, v) if v else (y[i], .01))
            for i, v in zip(c, settle(want, [box[i]["h"] for i in c], [THIN if bend(a) or bend(b) else GAP_Y for a, b in zip(c, c[1:])])):
                y[i] = v
    places, room, x = {}, {}, 0
    for c in cols:
        wide = max(box[i]["w"] for i in c) if c else 0
        for i in c:
            lone = not left[i] and right[i]  # beginnings stand close to what they feed
            places[i] = (x + (wide - box[i]["w"] / 2 if lone else wide / 2 if bend(i) else box[i]["w"] / 2), y[i])
            room[i] = (x + box[i]["w"] / 2, x + wide - box[i]["w"] / 2)
        x += wide + gap
    return places, via, room


def frame(boxes, places):
    """left, bottom, right, top"""
    return (min(places[i][0] - b["w"] / 2 for i, b in boxes.items()), min(places[i][1] - b["h"] / 2 for i, b in boxes.items()),
            max(places[i][0] + b["w"] / 2 for i, b in boxes.items()), max(places[i][1] + b["h"] / 2 for i, b in boxes.items()))


def scheme(boxes, wires, groups, title=(480, 108), plain=()):
    """The whole drawing. groups: {name: [ids]}. plain: wires that cannot bend. Returns {"places", "titles": {group: (x, y)}, "bends": {bend: (x, y)}, "wires": {wire: [bends]}, "frames"}. Only bends without which a wire would run over a node are left."""
    of = {i: g for g, m in groups.items() for i in m}
    inner, big, pins, vias, slide, rooms = {}, {}, {}, {}, {}, {}
    for g, m in groups.items():
        own = {i: boxes[i] for i in m}
        ins, outs, lines, names = {}, {}, [], {}
        for w in wires:
            a, p, b, q = w
            if of[a] == g == of[b]:
                line = w
            elif of[a] == g:
                pin = outs.setdefault((a, p), ("pin", g, "out", a, p))
                line = (a, p, pin, 0)
            elif of[b] == g:
                pin = ins.setdefault((a, p), ("pin", g, "in", a, p))
                line = (pin, 0, b, q)
            else:
                continue
            if line not in names:
                lines.append(line)
            names.setdefault(line, []).append(w)
        own.update({p: RELAY for p in (*ins.values(), *outs.values())})
        places, via, free = arrange(own, lines, tuple(ins.values()), tuple(outs.values()))
        l, b, r, t = frame(own, places)
        r = max(r, l + title[0])
        t += GAP_Y + title[1]
        mid = (l + r) / 2, (b + t) / 2
        inner[g] = {i: (x - mid[0], y - mid[1]) for i, (x, y) in places.items()}
        rooms[g] = {i: (a - mid[0], b - mid[0]) for i, (a, b) in free.items()}
        slide.update({i: (free[i][0] - mid[0], free[i][1] - mid[0], g) for i in m})
        inner[g]["title"] = (l + title[0] / 2 - mid[0], t - title[1] / 2 - mid[1])
        left, right = sorted(ins.values(), key=lambda p: -places[p][1]), sorted(outs.values(), key=lambda p: -places[p][1])
        big[g] = {"w": r - l + 60, "h": t - b + 60, "ins": [inner[g][p][1] for p in left], "outs": [inner[g][p][1] for p in right]}
        pins[g] = {p: n for part in (left, right) for n, p in enumerate(part)}
        for line, ws in names.items():
            for w in ws:
                vias.setdefault(w, {})[g] = [(g, d, side) for d in via[line] for side in (0, 1)]
    across, between = {}, []
    for w in wires:
        a, p, b, q = w
        if of[a] != of[b]:
            line = (of[a], pins[of[a]][("pin", of[a], "out", a, p)], of[b], pins[of[b]][("pin", of[b], "in", a, p)])
            across[w] = line
            if line not in between:
                between.append(line)
    outer, over, wide = arrange(big, between, gap=GAP_X)
    places, titles, spots, paths = {}, {}, {}, {}
    for g, ps in inner.items():
        ox, oy = outer[g]
        for i, (x, y) in ps.items():
            if i == "title":
                titles[g] = (x + ox, y + oy)
            elif i in boxes:
                places[i] = (x + ox, y + oy)
            elif i[0] == "pin":
                spots[(g, i)] = (x + ox, y + oy)
            else:  # straight through its column, from edge to edge
                for side in (0, 1):
                    spots[(g, i, side)] = (rooms[g][i][side] + ox, y + oy)
    for d, at in outer.items():
        if d not in big:
            for side in (0, 1):
                spots[(None, d, side)] = (wide[d][side], at[1])
    for w in wires:
        a, p, b, q = w
        paths[w] = vias.get(w, {}).get(of[a], []) if of[a] == of[b] else [*vias[w][of[a]], (of[a], ("pin", of[a], "out", a, p)), *((None, d, side) for d in over[across[w]] for side in (0, 1)), (of[b], ("pin", of[b], "in", a, p)), *vias[w][of[b]]]
    paths.update({w: [] for w in plain})
    rects = lambda: [(i, places[i], b["w"] / 2 - 4, b["h"] / 2 - 4) for i, b in boxes.items()] + [(("title", g), at, title[0] / 2, title[1] / 2) for g, at in titles.items()]

    def clear(a, b):
        """Whether the wire between two ends runs over no node. An end: (id, x, y)."""
        line = curve(a[1:], b[1:])
        return not any(abs(x - cx) < w and abs(y - cy) < h for i, (cx, cy), w, h in now if i not in (a[0], b[0]) for x, y in line)

    def ends(w, path):
        a, p, b, q = w
        (ax, ay), (bx, by) = places[a], places[b]
        half = RELAY["w"] / 2
        stops = [(a, ax + boxes[a]["w"] / 2, ay + (boxes[a]["outs"] or [0])[min(p, len(boxes[a]["outs"] or [0]) - 1)])]
        for d in path:
            stops += [(d, spots[d][0] - half, spots[d][1]), (d, spots[d][0] + half, spots[d][1])]
        stops.append((b, bx - boxes[b]["w"] / 2, by + (boxes[b]["ins"] or [0])[min(q, len(boxes[b]["ins"] or [0]) - 1)]))
        return list(zip(stops[::2], stops[1::2]))
    now = rects()
    near = {i: [w for w in wires if i in (w[0], w[2])] for i in boxes}
    hits = lambda ws, full: sum(not clear(*e) for w in ws for e in ends(w, paths[w] if full else []))
    for i, (low, high, g) in slide.items():  # a narrow node in a wide column stands where its wires are free
        if high - low > 1 and (bad := hits(near[i], True)):
            for x in (low, high, (low + high) / 2):
                was = places[i]
                places[i] = (x + outer[g][0], was[1])
                now = rects()
                if (n := hits(near[i], True)) < bad:
                    bad = n
                else:
                    places[i] = was
                    now = rects()
    lanes, floor = {}, min(outer[g][1] - b["h"] / 2 for g, b in big.items())
    for w in wires:  # or its wire first runs straight to the edge of the column, and comes straight in from the other edge
        if w not in plain and hits([w], True):
            a, p, b, q = w
            out = lambda g, x, y, *n: spots.setdefault((g, ("edge", *n)), (x, y)) and (g, ("edge", *n))
            path, (_, x0, y0), (_, x1, y1) = list(paths[w]), ends(w, [])[0][0], ends(w, [])[0][1]
            if of[a] != of[b]:
                far, near_ = path.index((of[a], ("pin", of[a], "out", a, p))), path.index((of[b], ("pin", of[b], "in", a, p)))
                path.insert(near_, out(None, wide[of[b]][0] - big[of[b]]["w"] / 2 - 24, spots[path[near_]][1], "in", a, p, of[b]))
                if outer[of[a]][0] >= outer[of[b]][0]:  # backwards: a lane of its own below everything
                    lane = lanes.setdefault((a, p), floor - 60 - 48 * len(lanes))
                    path[far + 1:near_] = [out(None, wide[of[a]][1] + big[of[a]]["w"] / 2 + 72, lane, "down", a, p), out(None, wide[of[b]][0] - big[of[b]]["w"] / 2 - 72, lane, "up", a, p, of[b])]
                path.insert(far + 1, out(None, wide[of[a]][1] + big[of[a]]["w"] / 2 + 24, spots[path[far]][1], "out", a, p))
            low, high, g = slide[a]
            path.insert(0, out(g, high + boxes[a]["w"] / 2 + 24 + outer[g][0], y0, "from", a, p))
            low, high, g = slide[b]
            path.append(out(g, low - boxes[b]["w"] / 2 - 24 + outer[g][0], y1, "to", *w))
            was, bad = paths[w], hits([w], True)
            paths[w] = path
            if hits([w], True) >= bad:
                paths[w] = was
    for d in sorted({d for p in paths.values() for d in p}, key=str):
        users = [w for w, p in paths.items() if d in p]
        if all(clear(*e) for w in users for e in ends(w, [x for x in paths[w] if x != d])):
            for w in users:
                paths[w] = [x for x in paths[w] if x != d]
    used = {d for p in paths.values() for d in p}
    lines = {w: ends(w, p) for w, p in paths.items()}
    return {"places": places, "titles": titles, "bends": {d: spots[d] for d in used}, "wires": paths, "lines": lines,
            "frames": {g: (outer[g][0] - b["w"] / 2, outer[g][1] - b["h"] / 2, outer[g][0] + b["w"] / 2, outer[g][1] + b["h"] / 2) for g, b in big.items()},
            "over": [w for w, es in lines.items() for e in es if not clear(*e)]}
