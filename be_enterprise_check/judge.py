from __future__ import annotations

import stat


def kind_from_mode(mode: int) -> str:
    if stat.S_ISLNK(mode):
        return "symlink"
    if stat.S_ISREG(mode):
        return "file"
    return "unreadable"


def judge(raw: bytes) -> tuple[int, bytes]:
    if len(raw) > 64:
        return 1, b"error too-large\n"
    if raw.endswith(b"\n"):
        raw = raw[:-1]
    if any(not (48 <= byte <= 57 or byte == 46) for byte in raw):
        return 1, b"error bad-char\n"
    dot_positions = tuple(index for index, byte in enumerate(raw) if byte == 46)
    if not ((len(raw) == 10 and not dot_positions)
            or (len(raw) == 12 and dot_positions == (4, 8))
            or (len(raw) == 13 and dot_positions == (1, 5, 9))):
        return 1, b"error bad-char\n" if dot_positions else b"error bad-length\n"
    digits = raw.replace(b".", b"")
    expected = f"{97 - (int(digits[:8]) % 97):02d}".encode("ascii")
    if digits[8:] != expected:
        return 1, b"error bad-check\n"
    return 0, b"be-enterprise-check " + digits + b"\n"
