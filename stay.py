#!/usr/bin/env python3
"""A terminal that stays when nobody looks at it, for a character on another computer: the program thinks it has a terminal of its own, and whoever may log in there can look into it, type, and leave again.

  stay.py serve SOCKET COMMAND...    runs the command in it (a user service does that)
  stay.py look SOCKET                shows it here, for example through ssh -t. Ctrl+C only closes the view: the character stays awake

The socket belongs to the user alone. Several people can look at once; then the window is as large as the smallest of theirs, for lines that are too long for one of them would break his whole screen, and it grows again when that one leaves."""
import fcntl, os, pathlib, pty, select, signal, socket, struct, sys, termios, time, tty

KEPT = 200_000  # so many bytes of the past somebody who comes sees again
CLOSE = b"\x03"
RESET = b"\x1b[r\x1b[0m\x1b[?25h\x1b[?2004l\x1b[?1l\x1b[999;1H\r\n"


def size(fd, high, wide):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", high, wide, 0, 0))


def packet(kind, data):
    return kind + struct.pack("!I", len(data)) + data


def packets(waiting):
    """Takes the whole packets out of what has come: [(kind, data)]."""
    out = []
    while len(waiting) >= 5 and len(waiting) >= 5 + (n := struct.unpack("!I", waiting[1:5])[0]):
        out.append((bytes(waiting[:1]), bytes(waiting[5:5 + n])))
        del waiting[:5 + n]
    return out


def serve(at, command):
    at = pathlib.Path(at).expanduser()
    at.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    at.unlink(missing_ok=True)
    door = socket.socket(socket.AF_UNIX)
    os.umask(0o077)
    door.bind(str(at))
    door.listen(4)
    child, fd = pty.fork()
    if not child:
        for name in ("COLUMNS", "LINES"):
            os.environ.pop(name, None)
        os.environ.update(TERM="xterm-256color", STAY="1")  # console.py says then what Ctrl+C does here
        os.execvp(command[0], command)
    size(fd, 30, 100)
    signal.signal(signal.SIGTERM, lambda *_: os.kill(child, signal.SIGTERM))  # it says good night first
    past, open_, sizes, long, fresh = bytearray(), {}, {}, False, set()  # sizes: how large everybody's window is; long: more has been shown than is kept; fresh: who has just come
    calm = None  # when the program is asked to paint everything anew: a moment after the last change of size, for a terminal forgets with every change, and there and back again looks to the program like no change

    def fit():
        """Returns whether somebody looks."""
        if sizes:
            high, wide = (min(x) for x in zip(*sizes.values()))
            size(fd, high - 1, wide)  # a change in any case, so that everything is painted anew
            size(fd, high, wide)
        return bool(sizes)

    def bye(c):
        nonlocal calm
        open_.pop(c, None)
        c.close()
        if sizes.pop(c, None) and fit():
            calm = time.monotonic() + .2
    while True:
        ready = select.select([door, fd, *open_], [], [], None if calm is None else max(0, calm - time.monotonic()))[0]
        if calm is not None and time.monotonic() >= calm:
            calm = None
            os.write(fd, b"\x0c")
        if fd in ready:
            try:
                data = os.read(fd, 65536)
            except OSError:
                data = b""
            if not data:
                break
            past += data
            long = long or len(past) > KEPT
            del past[:-KEPT]
            for c in list(open_):
                try:
                    c.sendall(data)
                except OSError:  # gone, or it does not read any more
                    bye(c)
        if door in ready:
            c = door.accept()[0]
            c.settimeout(5)
            open_[c] = bytearray()
            try:
                c.sendall(b"\x1b[2J\x1b[H" if long else bytes(past))
                fresh.add(c)
            except OSError:
                bye(c)
        for c in [c for c in ready if c in open_]:
            try:
                data = c.recv(65536)
            except OSError:
                data = b""
            if not data:
                bye(c)
                continue
            open_[c] += data
            for kind, data in packets(open_[c]):
                if kind == b"s" and len(data) == 4:
                    high, wide = struct.unpack("!HH", data)
                    if 5 < high < 1000 and 20 < wide < 2000:
                        sizes[c] = high, wide
                        fit()
                    if long or c not in fresh:  # the program knows its history better than the bytes do: they are mostly its bottom lines, again and again
                        calm = time.monotonic() + .2
                    fresh.discard(c)
                elif kind == b"i":
                    os.write(fd, data)
    at.unlink(missing_ok=True)
    return os.waitstatus_to_exitcode(os.waitpid(child, 0)[1])


def look(at):
    c = socket.socket(socket.AF_UNIX)
    try:
        c.connect(str(pathlib.Path(at).expanduser()))
    except OSError:
        sys.exit("Он спит: программа сейчас не работает.")
    before = termios.tcgetattr(0)

    def told(*_):
        wide, high = os.get_terminal_size()
        c.sendall(packet(b"s", struct.pack("!HH", high, wide)))
    signal.signal(signal.SIGWINCH, told)
    over = "связь закрыта"
    try:
        tty.setraw(0)
        told()
        while True:
            ready = select.select([0, c], [], [])[0]
            if c in ready:
                data = c.recv(65536)
                if not data:
                    over = "он уснул"
                    break
                while data:
                    data = data[os.write(1, data):]
            if 0 in ready:
                data = os.read(0, 65536)
                if not data or data == CLOSE:
                    over = "консоль закрыта, он не спит"
                    break
                c.sendall(packet(b"i", data))
    except OSError:
        pass
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, before)
        os.write(1, RESET + over.encode() + b"\r\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"] and len(sys.argv) > 3:
        sys.exit(serve(sys.argv[2], sys.argv[3:]))
    if sys.argv[1:2] == ["look"] and len(sys.argv) == 3:
        sys.exit(look(sys.argv[2]))
    sys.exit(__doc__)
