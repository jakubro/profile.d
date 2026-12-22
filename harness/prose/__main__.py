"""Check the planted sources, then every listed file; print each offence and exit 1 on any.

`--javascript` adds tracked JS and TS files outside `JS_SKIPPED`.
Every run first checks planted sources, and fails when one reads wrong or no file is listed.
"""

from __future__ import annotations

import re
import sys

from _prose_scan import matched
from js_prose import js_offences
from prose_files import REPO_ROOT, js_files, python_files, shell_files
from python_prose import prose_offences
from shell_prose import shell_offences


JAVASCRIPT = "--javascript" in sys.argv[1:]
PATHS = [path.rstrip("/") for path in sys.argv[1:] if not path.startswith("--") and path != "."]
PLANTED = [
    ("python: a module without a docstring", "python", "x = 1\n", "1:missing-docstring"),
    ("python: a non-ASCII comment", "python", '"""Say hi."""\n# a \u2014 b\n', "2:comment"),
    ("python: non-ASCII in a string literal", "python", '"""Say hi."""\nx = "\u2014"\n', ""),
    ("shell: a file without a header", "shell", "#!/bin/bash\necho hi\n", "1:missing-header"),
    ("shell: a shebang and nothing else", "shell", "#!/bin/bash\n", "1:missing-header"),
    (
        "shell: a non-ASCII comment",
        "shell",
        "#!/bin/bash\n# Print \u2014 a greeting.\necho hi\n",
        "2:comment",
    ),
    (
        "shell: non-ASCII in a trailing comment and a heredoc body",
        "shell",
        "#!/bin/bash\n# Say hi.\necho hi # \u2014\ncat <<EOF\n# \u2014\nEOF\n",
        "",
    ),
    ("javascript: a file without a header", "javascript", "const a = 1\n", "1:missing-header"),
    (
        "javascript: a non-ASCII line comment",
        "javascript",
        "/** Say hi. */\nconst a = 1 // \u2014\n",
        "2:comment",
    ),
    (
        "javascript: a non-ASCII block comment",
        "javascript",
        "/** Say hi.\n * a \u2014 b\n */\nconst a = 1\n",
        "2:comment",
    ),
    (
        "javascript: non-ASCII in strings, templates, regex classes and JSX text",
        "javascript",
        (
            "/** Say hi. */\nconst a = '\u2014' + `\u2014${b}\u2014` + /[\u2014]/.source"
            " + <p>\u2014 // \u2014</p>\n"
        ),
        "",
    ),
    (
        "javascript: a comment after a self-closing tag",
        "javascript",
        "/** Say hi. */\nconst a = <A b={x} /> // \u2014\n",
        "2:comment",
    ),
    (
        "javascript: a comment after an apostrophe in JSX text",
        "javascript",
        "/** Say hi. */\nconst a = <p>don't</p> // \u2014\n",
        "2:comment",
    ),
    (
        "javascript: a comment after a regex holding quotes",
        "javascript",
        "/** Say hi. */\nif (a) /\"'/.test(b) // \u2014\n",
        "2:comment",
    ),
    (
        "javascript: a comment after a left shift",
        "javascript",
        "/** Say hi. */\nconst n = 1<<a; const m = b>c\nconst b = 2 // \u2014\n",
        "3:comment",
    ),
    (
        "javascript: a comment after a postfix increment and a division",
        "javascript",
        "/** Say hi. */\nlet a = i++ / 2 // \u2014\n",
        "2:comment",
    ),
    (
        "typescript: a comment after a non-null assertion and a division",
        "typescript",
        "/** Say hi. */\nconst a = x! / 2 // \u2014\n",
        "2:comment",
    ),
    (
        "tsx: a comment after a generic arrow",
        "tsx",
        "/** Say hi. */\nconst f = <T,>(x: T) => x\nconst b = 2 // \u2014\n",
        "3:comment",
    ),
    (
        "tsx: a comment after a generic function type",
        "tsx",
        "/** Say hi. */\ntype F = <T>(x: T) => T\nconst b = 2 // \u2014\n",
        "3:comment",
    ),
    (
        "tsx: a comment after a constrained generic arrow",
        "tsx",
        (
            "/** Say hi. */\nconst f = <T extends Record<string, unknown>>(x: T) => x\n"
            "const b = 2 // \u2014\n"
        ),
        "3:comment",
    ),
    (
        "tsx: a comment after a const generic arrow",
        "tsx",
        "/** Say hi. */\nconst f = <const T,>(x: T) => x\nconst b = 2 // \u2014\n",
        "3:comment",
    ),
    (
        "tsx: a comment after a JSX element with type arguments",
        "tsx",
        "/** Say hi. */\nconst a = <Foo<Bar> b={x} />\nconst b = 2 // \u2014\n",
        "3:comment",
    ),
    (
        "shell: a comment after an arithmetic shift",
        "shell",
        "#!/bin/bash\n# Say hi.\nx=$(( 1 << 2 ))\n# \u2014\n",
        "4:comment",
    ),
    (
        "shell: a comment after a heredoc whose delimiter holds a hyphen",
        "shell",
        "#!/bin/bash\n# Say hi.\ncat <<END-X\nx\nEND-X\n# \u2014\n",
        "6:comment",
    ),
    (
        "shell: a comment after a heredoc whose delimiter is partly quoted",
        "shell",
        '#!/bin/bash\n# Say hi.\ncat <<E"OF"\nx\nEOF\n# \u2014\n',
        "6:comment",
    ),
    (
        "shell: heredoc markers in a comment, a multi-line string and multi-line arithmetic",
        "shell",
        (
            "#!/bin/bash\n# Say hi.\necho hi # see <<EOF docs\n"
            "awk '\n  # x << \u2014\n' f\nx=$((\n  1 << 2\n))\n"
        ),
        "",
    ),
    (
        "shell: a heredoc that is never closed",
        "shell",
        "#!/bin/bash\n# Say hi.\ncat <<EOF\nx\n",
        "3:heredoc",
    ),
]
_FOUND = re.compile(r":(\d+): \[([\w-]+)\]")


def _found(offence: str) -> str:
    return ":".join(matched(_FOUND, offence, offence.index(":")).groups())


def _self_check() -> list[str]:
    runs = {
        "python": lambda source: prose_offences(source, "planted.py"),
        "shell": lambda source: shell_offences(source, "planted.sh"),
        "javascript": lambda source: js_offences(source, "planted.jsx"),
        "typescript": lambda source: js_offences(source, "planted.ts"),
        "tsx": lambda source: js_offences(source, "planted.tsx"),
    }

    return [
        name
        for name, kind, source, expected in PLANTED
        if " ".join(_found(line) for line in runs[kind](source)) != expected
    ]


missed = _self_check()

if missed:
    print(
        "\n".join(f"prose.py: the check misread a planted source: {name}" for name in missed),
        file=sys.stderr,
    )
    sys.exit(1)

python, shell = python_files(PATHS), shell_files(PATHS)
javascript = js_files(PATHS) if JAVASCRIPT else []

if not python and not shell and not javascript:
    print("prose.py: the check lists no file to check", file=sys.stderr)
    sys.exit(1)

offences = [
    line
    for relative in python
    for line in prose_offences((REPO_ROOT / relative).read_text(encoding="utf-8"), relative)
] + [
    line
    for relative in shell
    for line in shell_offences((REPO_ROOT / relative).read_text(encoding="utf-8"), relative)
]
offences += [
    line
    for relative in javascript
    for line in js_offences((REPO_ROOT / relative).read_text(encoding="utf-8"), relative)
]

if offences:
    print("\n".join(offences), file=sys.stderr)
    sys.exit(1)
