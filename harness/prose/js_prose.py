"""Report a missing header and non-ASCII comment characters in a JavaScript or TypeScript source.

JSX text is not code. Each source opens with a comment, and every comment in it is ASCII.
"""

from __future__ import annotations

import re
from bisect import bisect_left
from pathlib import Path

from _prose_scan import matched, offence


_REGEX_WORDS = {
    "return",
    "typeof",
    "case",
    "in",
    "of",
    "delete",
    "void",
    "throw",
    "new",
    "else",
    "do",
    "yield",
    "await",
    "instanceof",
}
_BLOCK_BEFORE = {"", ";", "{", "}", ")", "=>", "else", "do", "try", "finally"}
_CONTROL = {"if", "while", "for", "with"}
_TOKEN = re.compile(
    r"""(?P<space>\s+)|(?P<line>//[^\n]*)|(?P<open>/\*)|(?P<word>[\w$]+)|(?P<quote>['"])|(?P<tick>`)"""
    r"""|(?P<arrow>=>)|(?P<op><<=?|>>>?=?|[<>]=|[=!]==?|&&=?|\|\|=?|\?\?=?|\+\+|--|\*\*=?|\.\.\.|\?\.)"""
    r"""|(?P<punct>.)""",
    re.DOTALL,
)
_STRING = {
    "'": re.compile(r"(?:[^'\\\n]|\\.)*'?", re.DOTALL),
    '"': re.compile(r'(?:[^"\\\n]|\\.)*"?', re.DOTALL),
}
_REGEX = re.compile(r"/(?:[^/\\\n\[]|\\.|\[(?:[^\]\\\n]|\\.)*\])*/?")
_TEMPLATE_TEXT = re.compile(r"[^`\\$]*")
_JSX_TAG_TEXT = re.compile(r"[^>/{'\"]*")
_JSX_TEXT = re.compile(r"[^{<]*")
_JSX_NAME = re.compile(r"[\w$.:-]*")
_GENERIC_HEAD = re.compile(r"<(?:const\s+)?[\w$]+(?:\s*[,=>]|\s+extends\b)")
_ANGLE_SPAN = 1000
_OPEN_PAREN = re.compile(r"\s*\(")


def js_offences(source: str, path: str) -> list[str]:
    """Return a line per non-ASCII character in a comment, and one for a missing header."""

    offences: list[str] = []
    body = source.removeprefix("\ufeff")
    body = body.split("\n", 1)[1] if body.startswith("#!") and "\n" in body else body

    if not body.lstrip().startswith(("//", "/*")):
        offences.append(f"{path}:1: [missing-header] the file opens without a header comment")

    suffix = Path(path).suffix
    scan = _JsComments(source, jsx=suffix not in {".ts", ".mts", ".cts"}, generics=suffix == ".tsx")

    for lineno, text in scan.comments():
        offences += [
            offence(path, lineno, "comment", char, text) for char in text if ord(char) > 127
        ]

    return offences


class _JsComments:
    def __init__(self, source: str, *, jsx: bool, generics: bool = False) -> None:
        self.source = source
        self.jsx = jsx
        self.generics = generics
        self.newline = False
        self.newlines = [match.start() for match in re.finditer("\n", source)]
        self.found: list[tuple[int, str]] = []
        self.last = ""
        self.operand = False

    def comments(self) -> list[tuple[int, str]]:
        self._code(0, closing=False)

        return self.found

    def _note(self, start: int, end: int) -> None:
        first = bisect_left(self.newlines, start) + 1

        for offset, text in enumerate(self.source[start:end].split("\n")):
            self.found.append((first + offset, text))

    def _code(self, index: int, *, closing: bool) -> int:
        source, size = self.source, len(self.source)
        parens: list[bool] = []
        braces: list[bool] = []
        self.last, self.operand, self.newline = "", False, False

        while index < size:
            token = matched(_TOKEN, source, index)
            kind, text, end = token.lastgroup, token.group(), token.end()

            if kind == "space":
                self.newline = self.newline or "\n" in text
                index = end
                continue

            if kind == "line":
                self._note(index, end)
                index = end
                self.newline = True
                continue

            if kind == "open":
                end = source.find("*/", index + 2)
                end = size if end == -1 else end + 2
                self._note(index, end)
                self.newline = self.newline or "\n" in source[index:end]
                index = end
                continue

            was_operand, after_newline = self.operand, self.newline
            self.newline = False

            if kind == "word":
                self.last, self.operand = text, text not in _REGEX_WORDS
                index = end
            elif kind == "quote":
                index = matched(_STRING[text], source, index + 1).end()
                self.last, self.operand = "'", True
            elif kind == "tick":
                index = self._template(index)
                self.last, self.operand = "'", True
            elif kind == "arrow":
                self.last, self.operand = "=>", False
                index = end
            elif kind == "op":
                postfix = text in {"++", "--"} and was_operand and not after_newline
                self.last, self.operand = text, postfix
                index = end
            elif text == "/" and not was_operand:
                index = matched(_REGEX, source, index).end()
                self.last, self.operand = "'", True
            elif text == "<" and self._starts_jsx(index):
                index = self._jsx(index)
                self.last, self.operand = "'", True
            else:
                index = end

                if text == "(":
                    parens.append(self.last in _CONTROL)
                    self.operand = False
                elif text == ")":
                    self.operand = not (parens.pop() if parens else False)
                elif text == "]":
                    self.operand = True
                elif text == "!":
                    self.operand = was_operand and not after_newline
                elif text == "{":
                    braces.append(self.last in _BLOCK_BEFORE or self.last in _CONTROL)
                    self.operand = False
                elif text == "}":
                    if not braces:
                        if closing:
                            return index

                        self.operand = True
                    else:
                        self.operand = not braces.pop()
                else:
                    self.operand = False

                self.last = text

        return size

    def _embedded(self, index: int) -> int:
        last, operand = self.last, self.operand
        index = self._code(index, closing=True)
        self.last, self.operand, self.newline = last, operand, False

        return index

    def _template(self, index: int) -> int:
        source, size = self.source, len(self.source)
        index += 1

        while index < size:
            index = matched(_TEMPLATE_TEXT, source, index).end()

            if index >= size:
                break

            if source[index] == "`":
                return index + 1

            if source[index] == "\\":
                index += 2
            elif source.startswith("${", index):
                index = self._embedded(index + 2)
            else:
                index += 1

        return size

    def _starts_jsx(self, index: int) -> bool:
        following = self.source[index + 1 : index + 2]

        if (
            not self.jsx
            or self.operand
            or not (following.isalpha() or following in {"_", "$", ">"})
        ):
            return False

        return not (self.generics and _generic_list(self.source, index))

    def _jsx(self, index: int) -> int:
        source, size = self.source, len(self.source)
        closing = source.startswith("</", index)
        index = matched(_JSX_NAME, source, index + (2 if closing else 1)).end()

        if self.generics and not closing and source.startswith("<", index):
            index = _angle_end(source, index) or index + 1

        while index < size:
            index = matched(_JSX_TAG_TEXT, source, index).end()

            if index >= size:
                return size

            char = source[index]

            if char == ">":
                index += 1
                break

            if source.startswith("/>", index):
                return index + 2

            if source.startswith("//", index):
                end = source.find("\n", index)
                end = size if end == -1 else end
                self._note(index, end)
                index = end
            elif source.startswith("/*", index):
                end = source.find("*/", index + 2)
                end = size if end == -1 else end + 2
                self._note(index, end)
                index = end
            elif char == "{":
                index = self._embedded(index + 1)
            elif char in "'\"":
                end = source.find(char, index + 1)
                index = size if end == -1 else end + 1
            else:
                index += 1
        else:
            return size

        if closing:
            return index

        while index < size:
            index = matched(_JSX_TEXT, source, index).end()

            if index >= size:
                break

            if source[index] == "{":
                index = self._embedded(index + 1)
            elif source.startswith("</", index):
                return self._jsx(index)
            else:
                index = self._jsx(index)

        return size


def _generic_list(source: str, index: int) -> bool:
    if not _GENERIC_HEAD.match(source, index):
        return False

    end = _angle_end(source, index)

    return end is not None and _OPEN_PAREN.match(source, end) is not None


def _angle_end(source: str, index: int) -> int | None:
    depth = 0

    for at in range(index, min(len(source), index + _ANGLE_SPAN)):
        if source[at] == "<":
            depth += 1
        elif source[at] == ">" and source[at - 1] != "=":
            depth -= 1

            if depth == 0:
                return at + 1

    return None
