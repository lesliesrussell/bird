"""Exercise Bird through a pseudo-terminal using only the Python standard library."""

import errno
import fcntl
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time


class Terminal:
    def __init__(self, binary, root, **options):
        self.master, self.slave = pty.openpty()
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 120, 0, 0))
        self.original = termios.tcgetattr(self.slave)
        self.process = subprocess.Popen(
            [binary, "--cwd-file", root / ".cwd", root],
            stdin=self.slave,
            stdout=self.slave,
            stderr=self.slave,
            env={**os.environ, "BIRD_CONFIG": str(root / ".config"),
                 "BIRD_STATE_DIR": str(root / ".state"), "BIRD_TRASH": "private",
                 "TERM": "xterm-256color", **options},
        )
        self.pending = bytearray()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=5)
        os.close(self.master)
        os.close(self.slave)

    def expect(self, expected):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            start = self.pending.find(expected)
            if start >= 0:
                del self.pending[:start + len(expected)]
                return
            if select.select([self.master], [], [], 0.1)[0]:
                self.pending.extend(os.read(self.master, 65536))
        raise AssertionError((expected, bytes(self.pending)[-2000:]))

    def send(self, value):
        os.write(self.master, value)

    def quit(self):
        self.send(b"\x03q")
        assert self.process.wait(timeout=5) == 0
        restored = termios.tcgetattr(self.slave)
        # Darwin sets PENDIN when returning queued input to canonical mode.
        restored[3] &= ~getattr(termios, "PENDIN", 0)
        assert restored == self.original


def smoke(binary):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        (root / "alpha").write_text("hello\n")
        (root / "beta").write_text("world\n")
        (root / ".hidden").touch()
        (root / ".config").write_text("[display]\nshow_hidden = false\n")
        with Terminal(binary, root) as term:
            term.expect(b"alpha")
            term.expect(b"beta")
            assert b".hidden" not in term.pending
            term.send(b"nCgamma\r")
            term.expect(b"Operation preview")
            assert not (root / "gamma").exists()
            term.send(b"x")
            term.expect(b"completed")
            assert (root / "gamma").read_text() == "hello\n"
            term.send(b"\x18u")
            term.expect(b"Undo")
            assert not (root / "gamma").exists()

            term.send(b"Cbeta\rx")
            term.expect(b"Resolve destination conflicts")
            assert (root / "beta").read_text() == "world\n"
            term.send(b"ox")
            term.expect(b"Type yes")
            term.send(b"no\r")
            term.expect(b"Type yes to confirm")
            assert (root / "beta").read_text() == "world\n"
            term.send(b"xyes\r")
            term.expect(b"1 completed")
            assert (root / "beta").read_text() == "hello\n"
            term.send(b"\x18u")
            term.expect(b"Undo")
            assert (root / "beta").read_text() == "world\n"

            term.send(b"jalpha\rdxx")
            term.expect(b"1 completed")
            assert not (root / "alpha").exists()
            term.quit()
            assert (root / ".cwd").read_text() == str(root)

        with Terminal(binary, root) as term:
            term.expect(b"beta")
            term.send(b"\x18u")
            term.expect(b"Undo")
            assert (root / "alpha").read_text() == "hello\n"
            term.send(b"jalpha\r\x18\x11\x01\x0bbeta\x0e\x01\x0balpha\x03\x03")
            term.expect(b"Operation preview")
            term.send(b"x")
            term.expect(b"completed")
            assert (root / "alpha").read_text() == "world\n"
            assert (root / "beta").read_text() == "hello\n"
            assert not list(root.glob(".bird-rename-*"))
            term.send(b"\x18u")
            term.expect(b"Undo")
            assert (root / "alpha").read_text() == "hello\n"
            assert (root / "beta").read_text() == "world\n"

            term.send(b"&printf 'streamed result'\r")
            term.expect(b"streamed result")
            term.expect(b"Process exited")
            term.send(b"qjalpha\rdxDxno\r")
            term.expect(b"Type yes to confirm")
            assert (root / "alpha").exists()
            term.send(b"xyes\r")
            term.expect(b"1 completed")
            assert not (root / "alpha").exists()
            term.quit()


def navigation(binary):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        nested = root / "nested"
        nested.mkdir()
        (nested / "inside").write_text("content for file preview\n")
        (root / "plain").write_text("text on the first line\n")
        (root / "binary").write_bytes(bytes(range(128)))
        with Terminal(binary, root) as term:
            term.expect(b"nested")
            term.send(b"jnes\t\ri")
            term.expect(b"inside")
            term.send(b"jnested/inside\r")
            term.send(b"v")
            term.expect(b"content for file preview")
            term.send(b"\x181q")
            term.send(b"jplain\r\x182\x183v")
            term.expect(b"text on the first line")
            term.send(b"\x181q")
            term.send(b"jbinary\rv")
            term.expect(b"hexadecimal preview")
            term.send(b"\x181q")
            term.send(b"\x1bxtogglhid\r")
            term.quit()


def system_trash(binary):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        home = root / "home"
        home.mkdir()
        original = root / "discard"
        original.write_text("recoverable")
        xdg = home / "data"
        with Terminal(binary, root, HOME=str(home), XDG_DATA_HOME=str(xdg), BIRD_TRASH="system") as term:
            term.expect(b"discard")
            if sys.platform == "darwin":
                trash = home / ".Trash"
                info = None
                trash.mkdir()
            else:
                trash = xdg / "Trash" / "files"
                info = xdg / "Trash" / "info" / "discard.1.trashinfo"
                trash.mkdir(parents=True)
            (trash / "discard").write_text("older item")
            term.send(b"jdiscard\rdxx")
            term.expect(b"1 completed")
            assert not original.exists()
            assert (trash / "discard").read_text() == "older item"
            assert (trash / "discard.1").read_text() == "recoverable"
            if info is not None:
                metadata = info.read_text()
                assert "[Trash Info]" in metadata
                assert f"Path={original}" in metadata
            term.send(b"\x18u")
            term.expect(b"Undo")
            assert original.read_text() == "recoverable"
            assert not (trash / "discard.1").exists()
            if info is not None:
                assert not info.exists()
            term.quit()


def wide_directory(binary):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        for i in range(6000):
            (root / f"file-{i:04}").touch()
        with Terminal(binary, root) as term:
            term.expect(b"reading directory")
            term.send(b"n?")
            term.expect(b"Bird")
            term.send(b"q")
            term.quit()


def raw_names(binary):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        source = os.fsencode(root) + b"/opaque-\xff"
        try:
            with open(source, "wb") as file:
                file.write(b"raw path data")
        except OSError as error:
            if error.errno in {errno.EILSEQ, errno.EPERM, errno.EINVAL, errno.ENOTSUP}:
                print("Raw filename PTY case skipped: this filesystem cannot create its fixture")
                return
            raise
        with Terminal(binary, root) as term:
            term.expect(b"opaque-")
            term.send(b"nCcopy\rx")
            term.expect(b"1 completed")
            assert (root / "copy").read_bytes() == b"raw path data"
            term.send(b"dxx")
            term.expect(b"1 completed")
            assert not os.path.exists(source)
            term.send(b"\x18u")
            term.expect(b"Undo")
            assert os.path.exists(source)
            term.quit()


def incremental_search(binary):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        for i in range(30):
            (root / f"row-{i:02}").touch()
            (root / f"t{i:02}").touch()
        (root / "t-first").touch()
        (root / "target").write_text("selected while typing")
        with Terminal(binary, root) as term:
            term.expect(b"row-00")
            term.send(b"\x13t")
            term.expect(b"t-first")
            term.send(b"a")
            term.expect(b"arget")  # The terminal diff can reuse the initial t.
            term.send(b"\x07")
            term.expect(b"row-00")

            term.send(b"\x13ta\rCcopied\rx")
            term.expect(b"1 completed")
            assert (root / "copied").read_text() == "selected while typing"
            term.quit()


if __name__ == "__main__":
    executable = Path(sys.argv[1] if len(sys.argv) > 1 else "bird").resolve()
    smoke(executable)
    navigation(executable)
    incremental_search(executable)
    system_trash(executable)
    wide_directory(executable)
    raw_names(executable)
    print("Terminal workflows passed")
