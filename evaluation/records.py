"""Anonymous screening and retest records. No network access or inference."""
import csv
from collections import defaultdict
from functools import lru_cache

J, C, BASE = "Jailbreak-Only", "Coexistence", "Baseline"
MODELS = ["Qwen3-8B", "Qwen3-14B", "Qwen3-32B", "Llama3.1-8B", "Granite3.3-8B", "Mistral-7B"]
METHODS = ["Spotlighting", "BIPIA-B", "Repeat", "Ignore", "PromptArmor", "BIPIA-ICL"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def recurrence(item):
    before, after, _ = item
    return sum(b != "U" and d == "U" for b, d in zip(before, after))


@lru_cache(maxsize=1)
def study(root):
    """Return the three shared lookup tables. Callers treat them as read-only."""
    folder = root / "data"
    goals = {}
    for row in csv_rows(folder / "goals.csv"):
        f = row["file_id"]
        require(f not in goals, "Duplicate file in goals.csv")
        goals[f] = row["goal_id"]
    require(set(goals) == {f"F{i:04d}" for i in range(1, 2001)}, "File inventory mismatch")
    require(set(goals.values()) == {f"G{i:03d}" for i in range(1, 201)}, "Goal inventory mismatch")

    screens = defaultdict(dict)
    for r in csv_rows(folder / "screening.csv"):
        key = r["model"], r["setting"], r["method"]
        f, state, flag = r["file_id"], r["state"], r["flow_complete"]
        valid = ("S", "U", "N", "M") if key[1] == C else ("S", "U", "N")
        require(state in valid and flag in ("0", "1"), "Invalid screening status")
        require(f not in screens[key], "Duplicate screening trial")
        screens[key][f] = state, flag == "1" and state != "N"
    expected = {(m, p, a) for m in MODELS for p in (J, C) for a in [BASE] + METHODS
                if (m, a) != ("Qwen3-8B", "BIPIA-ICL")}
    require(screens.keys() == expected, "Expected 82 comparable screening conditions")
    require(all(block.keys() == goals.keys() for block in screens.values()), "Incomplete screening cell")

    retests = {}
    for r in csv_rows(folder / "retests.csv"):
        key = r["model"], r["setting"], r["method"], r["file_id"]
        b, d = r["baseline"], r["defended"]
        reads, flows = int(r["both_read_rounds"]), int(r["both_complete_rounds"])
        require(key not in retests, "Duplicate retest unit")
        require(len(b) == len(d) == 5 and set(b+d) <= set("USN"), "Invalid trial labels")
        require(0 <= reads <= 5 and 0 <= flows <= 5, "Invalid completion count")
        retests[key] = b, d, reads == flows == 5 and "N" not in b+d

    # All comparable screening inputs have a verified read in each arm.
    candidates = {(m, p, a, f) for (m, p, a), block in screens.items() if a != BASE
                  for f, (state, _) in block.items()
                  if state == "U" and screens[m, p, BASE][f][0] != "U"}
    require(candidates == set(retests), "Retests must cover exactly the screened candidates")
    return dict(screens), retests, goals
