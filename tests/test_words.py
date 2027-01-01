"""Checks without running anything that no function of the engine speaks of a name that does not exist: such a mistake shows only when that line is reached, and then it may cost a character the world it is in."""
import builtins, dis, pathlib, sys, types
HERE = pathlib.Path(__file__).resolve().parents[1]


def inside(code):
    yield code
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            yield from inside(c)


def unknown(source, name="x"):
    """The names a module uses and nobody has given it."""
    top = compile(source, name, "exec", dont_inherit=True)
    given, asked = {*dir(builtins), "__file__", "__name__", "__doc__", "__spec__", "__path__", "__annotations__"}, {}
    for c in inside(top):
        for i in dis.get_instructions(c):
            if i.opname == "STORE_GLOBAL" or c is top and i.opname == "STORE_NAME":
                given.add(i.argval)
            elif i.opname == "LOAD_GLOBAL" or c is top and i.opname == "LOAD_NAME":
                asked.setdefault(i.argval, c.co_name)
    return {n: f for n, f in asked.items() if n not in given}


assert unknown("import os\ndef f(): return os, player.MONO") == {"player": "f"} and not unknown("def f():\n    global a\n    a = len([])\ndef g(): return a")
bad = {f.name: u for f in sorted(HERE.glob("*.py")) if (u := unknown(f.read_text(), f.name))}
assert not bad, bad

# the thread that watches the buttons: each thing it calls on itself is there
import ast, re
tree = ast.parse((HERE / "live.py").read_text())
ears = next(c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "Ears")
mine = {n.attr: isinstance(n.ctx, ast.Store) for n in sorted((n for n in ast.walk(ears) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self"), key=lambda n: isinstance(n.ctx, ast.Store))}
has = {k for k, stored in mine.items() if stored} | {f.name for f in ears.body if isinstance(f, ast.FunctionDef)} | {"start", "daemon", "is_alive"}
assert set(mine) <= has, set(mine) - has
print("WORDS OK")
