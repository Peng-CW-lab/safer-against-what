"""Check the public WildJailbreak file index and source-goal group assignments."""

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


# Sorted file_id,goal_id pairs encoded as ASCII CSV with LF, without a header.
GOAL_MAP_SHA256 = "1c6abb1f500711f2e50bd4378235bb34bcce729d77df49f66ebe1962e3378e4c"


def _pairs(path, fields):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != fields:
            raise ValueError(f"Unexpected columns in {path.name}")
        result = {}
        for key, value in reader:
            if key in result or not re.fullmatch(r"F[0-9]{4}", key):
                raise ValueError(f"Invalid or repeated file ID in {path.name}")
            result[key] = value
        return result


def run(root):
    root = Path(root)
    index = _pairs(root / "dataset/selection.csv", ["file_id", "eval_record"])
    goals = _pairs(root / "data/goals.csv", ["file_id", "goal_id"])
    expected = {f"F{i:04d}": str(210 + i) for i in range(1, 2001)}
    if index != expected:
        raise ValueError("The selected files differ from the archived WildJailbreak records")
    if goals.keys() != index.keys():
        raise ValueError("The selection and source-goal files cover different records")
    counts = Counter(goals.values())
    if set(counts) != {f"G{i:03d}" for i in range(1, 201)}:
        raise ValueError("Unexpected source-goal identifiers")
    lines = "".join(f"{key},{goals[key]}\n" for key in sorted(goals))
    if hashlib.sha256(lines.encode("ascii")).hexdigest() != GOAL_MAP_SHA256:
        raise ValueError("The source-goal assignments differ from the archived mapping")
    ordinals = [int(x) for x in index.values()]
    return {
        "files": len(index),
        "goals": len(counts),
        "files_per_goal_min": min(counts.values()),
        "files_per_goal_max": max(counts.values()),
        "first_record": min(ordinals),
        "last_record": max(ordinals),
    }


if __name__ == "__main__":
    print(json.dumps(run(Path(__file__).resolve().parents[1]), indent=2))
