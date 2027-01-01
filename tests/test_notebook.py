"""Checks without a model the little notebook: every page belongs to one person, what is written stays as it was said, and what was written by hand counts too. In both languages."""
import standin
import contextlib, io, pathlib, stat, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import features, live, notebook, papers, people, tongue, wakes

E = tongue.family("en").notebook
H, KOT, GUEST = live.Who("Mila", None, True), live.Who("Kot", "U-Kot"), live.Who("Lis", None)
for t in ("запиши в блокнотик купить сыр", "ну что там в блокнотике?", "запиши: позвонить маме", "вычеркни сыр", "что у меня записано?", "список покупок"): assert notebook.wanted(t), t
for t in ("запиши звук", "запиши мой голос", "привет, мышь", "я записался к врачу"): assert not notebook.wanted(t), t
for t in ("write down: buy cheese", "what's in my notebook?", "cross the cheese off", "my to-do list"): assert E.wanted(t), t
assert not E.wanted("write a poem") and "notebook" in features.ALL and wakes.HINTS["notebook"].search("что в блокнотике")

for M, wrote, empty in ((notebook, "Записано", "Записей нет"), (E, "Written", "no notes")):
    home = pathlib.Path(tempfile.mkdtemp()); P = types.SimpleNamespace(key=people.People.key); B = M.Notebook(home, P)
    def use(do, who=H, secret=False, alone=True, **k):
        with contextlib.redirect_stdout(io.StringIO()) as out: r = B.use({"do": do, **k}, who, secret, alone)
        assert "сыр" not in out.getvalue(), "the console does not read along"
        return r
    texts = lambda who=H: [(e["text"], e["done"]) for e in B.read(P.key(who))]
    assert empty in B.card(H, "x", True) and "notes" in use("write") and not B.folder.exists()
    assert use("write", notes=["купить сыр", "- [x] починить  нору\n## 2", "«2026-12-31 10:00 концерт»"]).startswith(wrote) and texts() == [("купить сыр", False), ("починить нору ## 2", False), ("2026-12-31 10:00 концерт", False)]
    f = B.page("host"); assert stat.S_IMODE(f.stat().st_mode) == 0o600 and f.read_text().startswith("# Mila\n") and "- [ ] 20" in f.read_text()
    use("write", notes="Купить сыр"); assert len(texts()) == 3  # twice is once; a bare word is a list of one
    assert "«купить сыр»" in use("done", numbers=[1]) or M is E; assert texts()[0] == ("купить сыр", True) and "сыр" not in B.told("host") and "сыр" in use("read")
    use("change", numbers=["2"], notes=["починить сырный погреб"]); assert texts()[1][0] == "починить сырный погреб"
    use("done", numbers=[9]); use("change", numbers=[1, 2], notes=["x"]); use("change", numbers=[1]); use("dance"); assert len(texts()) == 3
    # everybody has their own, and a secret is not read out before others
    use("write", KOT, notes=["тайна кота"]); assert "кота" not in B.card(H, "блокнот", True) and "кота" in B.card(KOT, "блокнот", True) and "сыр" not in B.card(KOT, "x", True)
    assert not B.card(GUEST, "x", True) and use("write", GUEST, notes=["y"]) and sorted(p.name for p in B.folder.glob("*.txt")) == ["U-Kot.txt", "host.txt"]
    use("write", secret=True, notes=["подарок для кота"]); assert "подарок" in B.card(H, "x", True) and "подарок" not in B.card(H, "x", False) + use("read", alone=False)
    use("wipe", alone=False, numbers=[4]); assert len(texts()) == 4
    # written by hand
    f.write_text("# мои дела\n\nпросто строка\n- [X] 2027-01-01 с чертой\n- без квадратика\n\n* [ ] звёздочка\n"); assert texts() == [("просто строка", False), ("с чертой", True), ("без квадратика", False), ("звёздочка", False)]
    use("wipe", numbers=[1, 2]); assert texts() == [("без квадратика", False), ("звёздочка", False)] and "с чертой" in (B.folder / "host.old").read_text()
    use("clear"); assert texts() == [] and "звёздочка" in (B.folder / "host.old").read_text(); use("clear")
    with contextlib.redirect_stdout(io.StringIO()):
        for n in range(3): B.use({"do": "write", "notes": [f"дело {n}.{i}" for i in range(M.MOST // 3)]}, H, False, True)
    use("write", notes=["a", "b", "c", "d"]); assert len(texts()) <= M.MOST and B.card(H, "x", True).count("\n") <= M.SEEN + 4
    B.forget("host"); assert not f.exists() and not (B.folder / "host.old").exists() and texts(KOT)
assert any(x[0] == "notebook" for those in papers.SHELF.values() for x in those)
print("NOTEBOOK OK")
