"""Report a missing header, non-ASCII comment characters and unclosed heredocs in a shell source.

The header is the first comment after the shebang.
Only whole-line comments outside heredoc bodies and quoted strings are checked for ASCII.
A heredoc the file never closes fails the check.
"""

from __future__ import annotations

import re

from _prose_scan import matched, offence


_BLANKS = re.compile(r"[ \t]*")
_ANSI_STRING = re.compile(r"\$'(?:[^'\\]|\\.)*'?", re.DOTALL)
_SHELL_CODE = {"code", "sub", "tick"}
_SHELL_WORD_END = " \t\n;|&<>()"


def shell_offences(source: str, path: str) -> list[str]:
    """Return a line per non-ASCII whole-line comment character, no header and unclosed heredoc."""

    lines = source.split("\n")
    body = lines[1:] if lines[0].startswith("#!") else lines
    first = next((line.strip() for line in body if line.strip()), "")
    offences: list[str] = []
    comments, unclosed = _shell_scan(source)

    if not first.startswith("#"):
        offences.append(f"{path}:1: [missing-header] the file opens without a header comment")

    for lineno in comments:
        line = lines[lineno - 1]
        offences += [
            offence(path, lineno, "comment", char, line) for char in line if ord(char) > 127
        ]

    offences += [
        f"{path}:{opened}: [heredoc] the heredoc <<{delimiter} is never closed"
        for delimiter, opened in unclosed
    ]

    return offences


def _shell_scan(source: str) -> tuple[list[int], list[tuple[str, int]]]:
    comments: list[int] = []
    pending: list[tuple[bool, str, int]] = []
    frames: list[list] = [["code", 0]]
    index, size, lineno, blank = 0, len(source), 1, True

    while index < size:
        char, frame = source[index], frames[-1]
        code = frame[0] in _SHELL_CODE

        if char == "\n":
            index, lineno, blank = index + 1, lineno + 1, True

            if pending and code:
                index, lineno, unclosed = _heredoc_bodies(source, index, lineno, pending)
                pending = []

                if unclosed:
                    return comments, unclosed

            continue

        was_blank, blank = blank, blank and char in " \t\r"

        if char == "\\":
            lineno += source.startswith("\n", index + 1)
            index += 2
        elif frame[0] == "arith":
            if char == "(":
                frame[1] += 1
            elif char == ")" and frame[1]:
                frame[1] -= 1
            elif char == ")":
                frames.pop()
                index += source.startswith("))", index)
            elif source.startswith("$(", index):
                frames.append(["sub", 0])
                index += 1

            index += 1
        elif char == '"' and frame[0] == "quote":
            frames.pop()
            index += 1
        elif source.startswith("$((", index):
            frames.append(["arith", 0])
            index += 3
        elif source.startswith("$(", index):
            frames.append(["sub", 0])
            index += 2
        elif char == "`":
            if frame[0] == "tick":
                frames.pop()
            else:
                frames.append(["tick", 0])

            index += 1
        elif not code:
            index += 1
        elif char == '"':
            frames.append(["quote", 0])
            index += 1
        elif char == "'":
            end = source.find("'", index + 1)
            end = size if end == -1 else end + 1
            lineno += source.count("\n", index, end)
            index = end
        elif source.startswith("$'", index):
            end = matched(_ANSI_STRING, source, index).end()
            lineno += source.count("\n", index, end)
            index = end
        elif source.startswith("((", index):
            frames.append(["arith", 0])
            index += 2
        elif char == "#" and (index == 0 or source[index - 1] in _SHELL_WORD_END):
            if was_blank:
                comments.append(lineno)

            end = source.find("\n", index)
            index = size if end == -1 else end
        elif source.startswith("<<<", index):
            index += 3
        elif source.startswith("<<", index):
            dashed = source.startswith("<<-", index)
            start = matched(_BLANKS, source, index + 2 + dashed).end()
            delimiter, index = _heredoc_word(source, start)

            if delimiter:
                pending.append((dashed, delimiter, lineno))
        elif frame[0] == "sub" and char == "(":
            frame[1] += 1
            index += 1
        elif frame[0] == "sub" and char == ")":
            if frame[1]:
                frame[1] -= 1
            else:
                frames.pop()

            index += 1
        else:
            index += 1

    return comments, [(delimiter, opened) for _, delimiter, opened in pending]


def _heredoc_bodies(
    source: str,
    index: int,
    lineno: int,
    pending: list[tuple[bool, str, int]],
) -> tuple[int, int, list[tuple[str, int]]]:
    size = len(source)

    for position, (dashed, delimiter, _) in enumerate(pending):
        while True:
            if index >= size:
                return size, lineno, [(word, opened) for _, word, opened in pending[position:]]

            end = source.find("\n", index)
            line = source[index:] if end == -1 else source[index:end]
            index, lineno = (size, lineno) if end == -1 else (end + 1, lineno + 1)

            if (line.lstrip("\t") if dashed else line).removesuffix("\r") == delimiter:
                break

    return index, lineno, []


def _heredoc_word(source: str, index: int) -> tuple[str, int]:
    word: list[str] = []
    size = len(source)

    while index < size and source[index] not in _SHELL_WORD_END:
        char = source[index]

        if char in "'\"":
            end = source.find(char, index + 1)
            end = size if end == -1 else end
            word.append(source[index + 1 : end])
            index = end + 1
        elif char == "\\":
            word.append(source[index + 1 : index + 2])
            index += 2
        else:
            word.append(char)
            index += 1

    return "".join(word), index
