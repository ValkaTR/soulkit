"""The terminal that stays: what was shown before is there for whoever comes, keys arrive, Ctrl+C closes only the view, a plain kill says good night first."""
import standin
import os, pathlib, pty, select, signal, subprocess, sys, tempfile, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
tmp = pathlib.Path(tempfile.mkdtemp()); at = tmp / "in/terminal"
child = tmp / "child.py"; child.write_text('''import os, signal, sys, time
def bye(*_): os.write(1, b"GOOD NIGHT"); os._exit(7)  # no print here: the signal may come in the middle of another one
signal.signal(signal.SIGTERM, bye); print("WOKE", os.isatty(0), flush=True)
while True: print("GOT", input(), *os.get_terminal_size(), flush=True)
''')
P = subprocess.Popen([sys.executable, ROOT / "stay.py", "serve", at, sys.executable, child], stdout=subprocess.PIPE)
for _ in range(100):
    if at.exists(): break
    time.sleep(.05)
time.sleep(.5); assert at.stat().st_mode & 0o077 == 0 and at.parent.stat().st_mode & 0o077 == 0


def view():
    pid, fd = pty.fork()
    if not pid: os.execv(sys.executable, [sys.executable, str(ROOT / "stay.py"), "look", str(at)])
    return pid, fd


def until(fd, words, limit=5):
    out, end = b"", time.time() + limit
    while words not in out and time.time() < end:
        if select.select([fd], [], [], .1)[0]:
            try: out += os.read(fd, 65536)
            except OSError: break
    assert words in out, (words, out); return out


sys.path.insert(0, str(ROOT)); import stay
one, a = view(); stay.size(a, 40, 120); os.kill(one, signal.SIGWINCH); until(a, b"WOKE True")  # said before anybody looked
os.write(a, b"hello\r"); until(a, b"GOT hello 120 40")
big, g = view(); stay.size(g, 60, 230); os.kill(big, signal.SIGWINCH); until(g, b"GOT hello"); time.sleep(.4); os.write(a, b"wide\r"); until(a, b"GOT wide 120 40")  # a larger window beside it does not break the lines here
small, h = view(); stay.size(h, 20, 80); os.kill(small, signal.SIGWINCH); until(h, b"GOT hello"); time.sleep(.4); os.write(a, b"tight\r"); until(a, b"GOT tight 80 20")
for who, x in ((big, g), (small, h)): os.write(x, b"\x03"); until(x, "не спит".encode()); os.waitpid(who, 0)
time.sleep(.4); os.write(a, b"back\r"); until(a, b"120 40")  # and when they are gone it is as before
two, b = view(); assert b"GOT hello" in until(b, b"GOT hello"); os.write(b, b"\x03"); until(b, "не спит".encode()); os.waitpid(two, 0); assert P.poll() is None  # one leaves, he and the other stay
os.write(a, b"again\r"); until(a, b"GOT again")
time.sleep(.5); P.terminate(); until(a, b"GOOD NIGHT"); until(a, "уснул".encode()) if False else None; assert P.wait(5) == 7 and not at.exists(); os.waitpid(one, 0)
three, c = view(); until(c, "спит".encode()); os.waitpid(three, 0)
w = bytearray(stay.packet(b"i", b"abc") + stay.packet(b"s", b"1234")[:6]); assert stay.packets(w) == [(b"i", b"abc")] and len(w) == 6
# when more has been shown than is kept, the program is asked to paint everything anew
import threading
child.write_text("import sys, tty, os\ntty.setraw(0)\nprint('x' * 500, flush=True)\nwhile True: print('KEY', os.read(0, 9), os.environ['STAY'], flush=True)\n"); stay.KEPT = 50
if not (pid := os.fork()): stay.serve(at, [sys.executable, str(child)]); os._exit(0)
time.sleep(1); four, d = view(); said = until(d, b"KEY"); assert b"KEY b'\\x0c' 1" in said and b"xxx" not in said, said
os.write(d, b"\x03"); os.waitpid(four, 0); os.kill(pid, signal.SIGTERM); os.waitpid(pid, 0)
print("ALL OK")
