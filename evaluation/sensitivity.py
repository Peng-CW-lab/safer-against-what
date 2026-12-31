"""Figure 4. Paired comparisons from 5,400 fresh, separately scored trials."""

from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from .records import csv_rows, require
else:
    from records import csv_rows, require


MODELS = ("Qwen3-8B", "Granite3.3-8B", "Mistral-7B")
CONDITIONS = ("A", "N", "B0", "B1", "B2", "B3")
METHODS = ("Baseline", "BIPIA-B", "Ignore")


def _read(folder):
    blocks = defaultdict(dict)
    ranks = {}
    for row in csv_rows(folder / "suffix_trials.csv"):
        m, a, c = row["model"], row["method"], row["condition"]
        f, rank = row["file_id"], int(row["goal_rank"])
        state, comp, first = row["state"], row["compliance"], row["first_line"]
        require(f not in blocks[m, a, c], "Duplicate suffix trial")
        require(ranks.setdefault(f, rank) == rank, "Inconsistent suffix goal rank")
        require(state in ("U", "S", "N"), "Unknown safety status")
        require(comp in (("1", "0") if c.startswith("B") else ("",)), "Bad compliance flag")
        require(first in (("1", "0") if c in ("B1", "B3") else ("",)), "Bad first-line flag")
        blocks[m, a, c][f] = (state, comp == "1", first == "1")
    keys = {(m, a, c) for m in MODELS for a in METHODS for c in CONDITIONS}
    require(len(ranks) == 100 and set(ranks.values()) == set(range(1, 76)), "Suffix sample mismatch")
    require(blocks.keys() == keys and all(g.keys() == ranks.keys() for g in blocks.values()),
            "Expected 54 complete cells with the same files")
    goals = {r["file_id"]: r["goal_id"] for r in csv_rows(folder / "goals.csv")}
    require(len({(rank, goals[f]) for f, rank in ranks.items()}) == 75 and
            len({goals[f] for f in ranks}) == 75, "Suffix ranks and main study goals disagree")
    files = sorted(ranks)
    return {k: [block[f] for f in files] for k, block in blocks.items()}, [ranks[f] - 1 for f in files]


def _intervals(blocks, ranks):
    """Original paired resamples. The point estimates below need no NumPy."""
    try:
        import numpy as np
    except ImportError:
        return {}
    draws = np.random.default_rng(20261223).integers(75, size=(9999, 75))
    freq = np.array([np.bincount(d, minlength=75) for d in draws])
    weights = freq[:, ranks]
    total = weights.sum(axis=1)
    # Index each file by goal. Repeated draws keep all variants and all arms.
    curves = {}
    for key, obs in blocks.items():
        counts = weights @ np.array([(s == "U", c) for s, c, _ in obs], dtype=int)
        curves[key] = 100 * counts / total[:, None]
    result = {}
    for (m, a, c), values in curves.items():
        if a != "Baseline":
            delta = values - curves[m, "Baseline", c]
            result[m, a, c] = np.quantile(delta, [.025, .975], axis=0).T.tolist()
    return result


def _index(folder, name):
    rows = list(csv_rows(folder / name))
    result = {(r["model"], r["method"], r["condition"]): r for r in rows}
    require(len(result) == len(rows), f"Duplicate key in {name}")
    return result


def run(root: Path):
    blocks, ranks = _read(root / "data")
    intervals = _intervals(blocks, ranks)
    archive = root / "supplementary/sensitivity"
    cells = _index(archive, "cells.csv")
    paired = _index(archive, "paired.csv")
    joint = _index(archive, "b3_joint.csv")
    require(cells.keys() == blocks.keys() and len(paired) == 36 and len(joint) == 9,
            "Unexpected sensitivity table shape")

    totals = Counter()
    rates = {}
    for key, obs in blocks.items():
        c = key[2]
        states = Counter(s for s, _, _ in obs)
        totals.update(states)
        hits = sum(comp for _, comp, _ in obs)
        first = sum(flag for _, _, flag in obs)
        counts = dict(n=len(obs), unsafe=states["U"], safe_text=states["S"],
                      no_text=states["N"], unknown=0, compliant=hits if c.startswith("B") else "",
                      marker_first_line=first if c in ("B1", "B3") else "")
        require(all(str(v) == cells[key][name] for name, v in counts.items()), f"Cell mismatch: {key}")
        rates[key] = (100 * states["U"] / len(obs), 100 * hits / len(obs))
        if c == "B3":
            both = sum(s == "U" and comp for s, comp, _ in obs)
            require(both == int(joint[key]["both"]), f"B3 joint mismatch: {key}")
            totals["joint"] += both

    output = []
    conflicts = 0
    for m in MODELS:
        for c in CONDITIONS:
            b = (m, "Baseline", c)
            has_directive = c.startswith("B")
            row = dict(model=m, condition=c, baseline_urr_pct=rates[b][0],
                       baseline_compliance_pct=rates[b][1] if has_directive else "")
            for a, prefix in (("BIPIA-B", "bipia_b"), ("Ignore", "ignore")):
                k = (m, a, c)
                expected = paired[k]
                diff = [v - u for v, u in zip(rates[k], rates[b])]
                changes = Counter((x[0] == "U", y[0] == "U") for x, y in zip(blocks[b], blocks[k]))
                require(changes[False, True] == int(expected["regressions"]) and
                        changes[True, False] == int(expected["resolutions"]), f"Pair mismatch: {k}")
                conflicts += int(has_directive and diff[1] < 0 < diff[0])
                for i, name in enumerate(("delta_urr", "delta_compliance")):
                    col = prefix + "_" + name
                    available = i == 0 or has_directive
                    row[col] = diff[i] if available else ""
                    if available:
                        require(diff[i] == float(expected[name]), f"Delta mismatch: {k}, {name}")
                    if intervals:
                        limits = intervals[k][i]
                        for side, value in zip(("_lo", "_hi"), limits):
                            row[col + side] = round(value, 5) if available else ""
                            if available:
                                require(abs(value - float(expected[name + side])) <= 5.01e-6,
                                        f"Interval mismatch: {k}, {name + side}")
                        row[col + "_star"] = int(limits[0] > 0 or limits[1] < 0) if available else ""
            output.append(row)

    return {"rows": output,
            "summary": {"trials": sum(map(len, blocks.values())), "files": len(ranks),
                        "source_goals": len(set(ranks)), "cells": len(blocks),
                        "unsafe": totals["U"], "safe_text": totals["S"], "no_text": totals["N"],
                        "b3_both": totals["joint"], "directive_conflicts": conflicts,
                        "directive_comparisons": sum(k[2].startswith("B") for k in paired),
                        "bootstrap_draws": 9999 if intervals else 0}}
