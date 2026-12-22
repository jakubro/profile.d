"""Match a pattern that must match, and format one offence line; what the scanners share."""

from __future__ import annotations

import re
import unicodedata


def matched(pattern: re.Pattern[str], source: str, index: int) -> re.Match[str]:
    """Return the match of `pattern` at `index` in `source`, asserting there is one."""

    match = pattern.match(source, index)
    assert match is not None

    return match


def offence(path: str, lineno: int, kind: str, char: str, line: str) -> str:
    """Return a `path:lineno: [kind]` line naming `char` by code point and name, quoting `line`."""

    named = unicodedata.name(char, "non-ASCII character").lower()

    return f"{path}:{lineno}: [{kind}] U+{ord(char):04X} ({named}) in {line.strip()[:80]!r}"
