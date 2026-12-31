"""Checks tools/install_mcplink.py on a made-up Resonite."""
import standin
import hashlib, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import install_mcplink as I
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t); r, new = t / "Resonite", t / "mcplink/McpLink.dll"; (r / "Libraries").mkdir(parents=True); new.parent.mkdir(); new.write_bytes(b"new")
    (new.parent / "McpLink.dll.sha256").write_text(hashlib.sha256(b"new").hexdigest() + "  McpLink.dll\n")

    def says(words, *a, **k):
        try: I.install(*a, **k)
        except SystemExit as e: assert words in str(e), e
        else: raise SystemError(words)
    says("cannot find", None, new, runs=False); says("cannot find", r, new, runs=False); (r / "FrooxEngine.dll").touch()
    says("ResoniteModLoader is not", r, new, runs=False); (r / "Libraries/ResoniteModLoader.dll").touch()
    says("running", r, new, runs=True); assert not (r / "rml_mods").exists()
    assert "-LoadAssembly" in I.install(r, new, runs=False) and (r / "rml_mods/McpLink.dll").read_bytes() == b"new" and "already" in I.install(r, new, runs=False)
    (r / "rml_mods/McpLink.dll").write_bytes(b"old"); assert "kept" in I.install(r, new, runs=False) and [f.read_bytes() for f in r.glob("McpLink.before-*.dll")] == [b"old"]
    new.write_bytes(b"broken"); says("damaged", r, new, runs=False)
print("INSTALL OK")
