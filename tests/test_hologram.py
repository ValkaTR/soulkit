"""Checks the holograms of her plots and boards: the white picture becomes light, the numbers below are those of the curve, ↻ plays it again, a closed panel ends everything, and white paper comes back by the console or when something fails. No model and no Resonite needed; needs gnuplot, bwrap and voice/.venv."""
import standin
import contextlib, io, json, math, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import hologram as H, live, plot, showing

# --- names and numbers
assert H.simple("u_{1}(t)") == "u<sub>1</sub>" and H.simple("^{238}U, T_{1/2} = 4") == "<sup>238</sup>U" and H.simple("<b>x</b>").count("<") == 0 and len(H.simple("очень длинное название кривой")) <= 18
assert [H.short(v) for v in (5623, 2.21e7, .0123, 0, -40)] == ["5620", "2.21·10⁷", "0.0123", "0", "−40"] and H.numeral(163)(-141.2) == "−141" and H.numeral(5)(-.0001) == "0.00" and H.parted("t, мс") == ("t", "мс")


class World:
    """As much of Resonite as a panel needs: slots that can be closed, and a counter behind ↻."""
    lost = False
    def __init__(self): self.n, self.slots, self.ops, self.presses, self.bad, self.lock = 0, {}, [], 0, "", threading.Lock()
    def set(self, i, **m): self.wired = i, m
    def call(self, tool, world=True, **a):
        with self.lock:
            if tool == "bulk_build":
                self.n += 1; n = self.n; spec = a["spec"]["slots"]
                ids = {x["id"]: f"{x['id']}.{n}" for s in spec for x in (s, *s.get("components", ()))}
                refs = [v[1:] for s in spec for v in (s.get("parent"), *(v for c in s.get("components", ()) for v in c["members"].values())) if isinstance(v, str) and v.startswith("@")]
                assert set(refs) <= set(ids) and len(ids) == sum(1 + len(s.get("components", ())) for s in spec), "every part has its own name, and is there"
                if self.bad and any(s["name"] == self.bad for s in spec): return {"ids": {**ids, "top": self.keep(n, spec)}, "memberErrors": ["bad"]}
                return {"ids": {**ids, "top": self.keep(n, spec)}}
            if tool == "ls": return {"children": []}
            if tool == "destroy": del self.slots[a["id"]]; return {}
            if tool == "get_slot":
                if a["id"] not in self.slots: raise live.Gone("No element")
                return {}
            if tool == "get_slot_transform": return {"global": {"position": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {"x": 1, "y": 1, "z": 1}}}
            if tool == "import_file": assert pathlib.Path(a["path"]).stat().st_size; return {"url": "local://" + pathlib.Path(a["path"]).name}
            if tool == "reflect_get":
                if a["path"] == "Value.Value":
                    if f"top.{a['target'].split('.')[1]}" not in self.slots: raise live.Gone("No element with RefID")
                    return {"value": self.presses}
                return {"value": True}
            if tool == "run_batch": self.ops.append((time.time(), a["ops"])); return {"results": [{"success": o["args"]["id"].split(".")[1] in {k.split(".")[1] for k in self.slots}} for o in a["ops"]]}
            return {}
    def keep(self, n, spec): self.slots[f"top.{n}"] = spec; return f"top.{n}"


def until(what, limit=8):
    end = time.time() + limit
    while not what() and time.time() < end: time.sleep(.02)
    assert what()


H.OPEN, H.WRITE, H.DRAW, H.PAUSE = (.05, .1), (.1, .3), (.1, .4), .02
D = lambda **g: plot.drawing(plot.full(plot.cleaned(g)))
quiet = lambda: contextlib.redirect_stdout(io.StringIO())
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t); (t / "plots").mkdir(); (t / "boards").mkdir()
    three = plot.paint(D(recipe="three_phase"), t / "plots", "three")
    P = H.Plot.beside(three); u = 400 * math.sqrt(2 / 3)
    assert len(P.fields) == 1 and len(P.curves) == 3 and P.span == (0, 40) and P.x == ("t", "мс") and len({c.colour for c in P.curves}) == 3
    # the number is the value there, and the point sits on the line
    assert abs(P.curves[0].at(5) - u) < .5 and "= 327 В" in P.curves[0].said(5) and P.curves[0].at(41) is None
    l, top, r, bottom = P.fields[0]; mid = P.curves[0].high(0); assert abs(mid - (top + bottom) / 2) < .001 and top < P.curves[0].high(u) < mid and P.curves[0].high(1e6) is None
    # two fields and a logarithmic axis; bars have nothing between them
    F = H.Plot.beside(plot.paint(D(recipe="filter"), t / "plots", "filter")); assert len(F.fields) == 2 and F.log and abs(F.there(.5) / math.sqrt(F.span[0] * F.span[1]) - 1) < 1e-9 and F.curves[0].field["bottom"] < F.curves[1].field["top"]
    bars = plot.paint(D(title="дом", x="час", y="P, кВт", curves=[{"name": "P", "style": "bars", "points": [[1, .4], [2, .9], [3, 2.4]]}]), t / "plots", "bars"); assert not H.Plot.beside(bars).curves and H.Plot.beside(bars).fields
    board = t / "boards" / "b.png"; board.write_bytes(three.read_bytes()); assert H.Plot.beside(board) is None

    # the switch in the console
    file = t / "holo.json"; h = H.Hologram(file, lambda: ["left", "right"]); assert h.on() and not file.exists()
    assert "белой бумаге" in h.typed("") and not h.on() and "голограммы" in h.typed("") and h.on() and "не поняла" in h.typed("синие") and h.on() and "белой" in h.typed("выкл") and not h.on() and "белой" in h.typed("off") and "голограммы" in h.typed("вкл") and file.stat().st_mode & 0o777 == 0o600
    file.write_text("{"); 
    with quiet(): assert h.on()
    file.unlink()

    w = World(); I = type("I", (), {"home": t}); G = showing.Gallery(w, ("side", True), lambda: I, holo=h); size = plot.size(three)
    drawn = lambda: [o["args"]["members"]["AlphaCutoff"] for _, ops in list(w.ops) for o in ops if "AlphaCutoff" in o["args"].get("members", {})]
    panels = lambda: [s for s in w.slots.values() if any(x["name"] == "Unfolds" for x in s)]
    with quiet():
        G._pin(three, "Три фазы", False, size, t)
        assert len(panels()) == 1 and not any(x["name"] == "Frame" for x in panels()[0]) and {"Close", "Again", "Name"} <= {x["name"] for x in panels()[0]}
        until(lambda: drawn() and abs(drawn()[-1]) < 1e-6 and len(w.slots) == 1); time.sleep(.3); a = drawn(); assert a == sorted(a, reverse=True) and a[0] > 1 and w.wired[0].startswith("again_n") and len(w.slots) == 1, "it is drawn once, and the sparks are gone"
        time.sleep(.2); assert len(drawn()) == len(a)
        texts = [o["args"]["members"]["Text"] for _, ops in w.ops for o in ops if "Text" in o["args"].get("members", {})]; assert "t = 40.0 мс" in texts
        lit = lambda: [o["args"]["active"] for _, ops in list(w.ops) for o in ops if o["args"]["id"].startswith("shut.") and "active" in o["args"]]; assert all(x.get("active") is False for x in panels()[0] if x["id"] in H.LATER) and lit()[0] is False and lit()[-1] is True
        # ↻
        w.presses = 1; until(lambda: len(drawn()) > len(a) and max(drawn()[len(a):]) > 1); until(lambda: abs(drawn()[-1]) < 1e-6)
        # closed in the middle of the film: nothing goes on
        w.presses = 2; n = len(drawn()); until(lambda: len(drawn()) > n + 3); G.look(); G.away(plots=True); time.sleep(.3); n = len(w.ops); time.sleep(.3); assert len(w.ops) == n and not w.slots and not any(x.name.endswith("(stay)") and x.is_alive() for x in threading.enumerate())
        # a board beside a plot, and one that is changed
        G._pin(board, "Формулы", False, size, t); G._pin(three, "Три фазы", False, size, t); assert len(panels()) == 2 and {p["kind"] for p in G.plots} == {"boards", "plots"}
        G._pin(three, "Другие", True, size, t); assert len(panels()) == 2; G.away(plots=True)
        # white paper: chosen, or because the light does not come out
        paper = lambda: len(G.plots) == 1 and not panels() and any(x["name"] == "Frame" for x in w.slots[G.plots[0]["id"]])
        h.typed("выкл"); G._pin(three, "Три фазы", False, size, t); assert paper(); G.away(plots=True); h.typed("вкл")
        was, H.HERE = H.HERE, t; G._pin(three, "Три фазы", False, size, t); assert paper(); G.away(plots=True); H.HERE = was
        parts = h.parts; h.parts = lambda *a: 1 / 0; G._pin(three, "Три фазы", False, size, t); assert paper(); G.away(plots=True); h.parts = parts; assert not w.slots
print("ALL OK")
