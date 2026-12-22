"""Report a missing module docstring and non-ASCII characters in Python docstrings and comments.

A docstring is a string opening a module, class or function; every other string is exempt.
"""

from __future__ import annotations

import ast
import io
import tokenize

from _prose_scan import offence


def prose_offences(source: str, path: str) -> list[str]:
    """Return a line per non-ASCII docstring/comment character, and one for no module docstring."""

    offences: list[str] = []
    lines = [line.removesuffix("\r") for line in source.split("\n")]
    tree = ast.parse(source)

    if ast.get_docstring(tree, clean=False) is None:
        offences.append(f"{path}:1: [missing-docstring] the module opens without a docstring")

    for node in ast.walk(tree):
        if not isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue

        if not node.body:
            continue

        first = node.body[0]

        if not isinstance(first, ast.Expr) or not isinstance(first.value, ast.Constant):
            continue

        if not isinstance(first.value.value, str):
            continue

        docstring = first.value
        last = docstring.end_lineno or docstring.lineno

        for lineno in range(docstring.lineno, last + 1):
            encoded = lines[lineno - 1].encode("utf-8")
            start = docstring.col_offset if lineno == docstring.lineno else 0
            end = docstring.end_col_offset if lineno == last else len(encoded)

            offences += [
                offence(path, lineno, "docstring", char, lines[lineno - 1])
                for char in encoded[start:end].decode("utf-8")
                if ord(char) > 127
            ]

    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            offences += [
                offence(path, token.start[0], "comment", char, lines[token.start[0] - 1])
                for char in token.string
                if ord(char) > 127
            ]

    return offences
