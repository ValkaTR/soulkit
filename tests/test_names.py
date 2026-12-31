"""Checks that no class or module defines the same name twice: the later one silently replaces the earlier (that once kept Claude from starting)."""
import standin
import ast, pathlib
bad = []
for f in sorted(pathlib.Path(__file__).resolve().parents[1].glob("*.py")):
    tree = ast.parse(f.read_text())
    for c in [tree, *(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef))]:
        seen = {}
        for n in c.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not any(isinstance(d, ast.Attribute) and d.attr in ("setter", "deleter") for d in n.decorator_list):
                if n.name in seen:
                    bad.append(f"{f.name}: {getattr(c, 'name', 'module')}.{n.name}, lines {seen[n.name]} and {n.lineno}")
                seen[n.name] = n.lineno
assert not bad, "\n".join(bad)
print("no name twice")
