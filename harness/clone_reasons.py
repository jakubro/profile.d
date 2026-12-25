"""Fail on a clone the jscpd SARIF report finds with no reason in .jscpd-reasons.json, or a reason with no clone.

Reasons are keyed by the report's jscpdCloneHash/v1, since no jscpd report names the fingerprints
the baseline keeps. Also fails when the report finds another number of clones than the baseline accepts.
With --list, first prints each clone with its reason and both sides of every pair.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from pathlib import Path


baseline = json.loads(Path(".jscpd-baseline.json").read_text(encoding="utf-8"))
accepted = sum(baseline["fingerprints"].values())
reasons = json.loads(Path(".jscpd-reasons.json").read_text(encoding="utf-8"))
report = next(argument for argument in sys.argv[1:] if argument != "--list")
run = json.loads(Path(report).read_text(encoding="utf-8"))["runs"][0]
roots = {
    key: Path(base["uri"].removeprefix("file://"))
    for key, base in run.get("originalUriBaseIds", {}).items()
}
pairs: dict[str, list[str]] = defaultdict(list)


def _side(location: dict) -> str:
    physical = location["physicalLocation"]
    path = roots[physical["artifactLocation"]["uriBaseId"]] / physical["artifactLocation"]["uri"]
    region = physical["region"]

    return f"{os.path.relpath(path)}:{region['startLine']}-{region['endLine']}"


for result in run["results"]:
    pairs[result["partialFingerprints"]["jscpdCloneHash/v1"]].append(
        f"{_side(result['locations'][0])} <-> {_side(result['relatedLocations'][0])}",
    )

if "--list" in sys.argv[1:]:
    for fingerprint in sorted(pairs):
        print(f"{fingerprint}  {reasons.get(fingerprint, '').strip() or '(no reason)'}")

        for pair in pairs[fingerprint]:
            print(f"    {pair}")

found = len(run["results"])
problems = [
    *(
        f"{fingerprint}: accepted without a reason ({'; '.join(sides)})"
        for fingerprint, sides in pairs.items()
        if not reasons.get(fingerprint, "").strip()
    ),
    *(
        f"{fingerprint}: reason for no accepted clone"
        for fingerprint in reasons
        if fingerprint not in pairs
    ),
]

if found != accepted:
    problems.append(
        f".jscpd-baseline.json accepts {accepted} clone{'s' * (accepted != 1)}, the scan finds {found}",
    )

if problems:
    print("\n".join(problems), file=sys.stderr)
    sys.exit(1)
