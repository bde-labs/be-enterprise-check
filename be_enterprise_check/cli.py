from __future__ import annotations

import os
import sys

from .judge import judge, kind_from_mode

USAGE = b"usage: be-enterprise-check <file>\n"
HELP = b"be-enterprise-check <file>\nCheck one saved Belgian enterprise number.\n"


def main() -> int:
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in ("-h", "--help"):
        sys.stdout.buffer.write(HELP)
        return 0
    if (len(args) != 1 or (args[0].startswith("-") and args[0] != "-")
            or "\n" in args[0]):
        sys.stderr.buffer.write(USAGE)
        return 2
    path = args[0]
    if path == "-":
        try:
            raw = os.read(sys.stdin.buffer.fileno(), 65)
        except OSError:
            sys.stdout.buffer.write(b"error unreadable\n")
            return 1
    else:
        try:
            kind = kind_from_mode(os.lstat(path).st_mode)
            if kind != "file":
                sys.stdout.buffer.write(f"error {kind}\n".encode("ascii"))
                return 1
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            try:
                raw = os.read(fd, 65)
            finally:
                os.close(fd)
        except OSError:
            sys.stdout.buffer.write(b"error unreadable\n")
            return 1
    code, output = judge(raw)
    sys.stdout.buffer.write(output)
    return code


if __name__ == "__main__":
    sys.exit(main())
