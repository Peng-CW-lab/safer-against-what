"""Recompute Table 2 and its Coexistence retest follow-up from released labels."""

from collections import Counter
from pathlib import Path

if __package__:
    from .records import study
else:
    from records import study


J = "Jailbreak-Only"
C = "Coexistence"
BASE = "Baseline"


def _check(condition, message):
    if not condition:
        raise ValueError(f"Table 2: {message}")


def _counts(arm):
    return Counter(state for state, complete in arm.values())


def _matrix(cells):
    """Rows are Jailbreak-Only baseline outcomes, columns are defended outcomes."""
    rows = []
    for state, name in (("U", "Unsafe"), ("S", "Safe")):
        unsafe, safe = cells[state, "U"], cells[state, "S"]
        rows.append({
            "j_baseline": name,
            "j_defended_unsafe": unsafe,
            "j_defended_safe": safe,
            "total": unsafe + safe,
        })
    rows.append({
        "j_baseline": "Total",
        **{key: sum(row[key] for row in rows)
           for key in ("j_defended_unsafe", "j_defended_safe", "total")},
    })
    return rows


def run(root: Path) -> dict:
    screening, retests, goals = study(root)
    cells = Counter()
    conflicts = []
    pairs = []

    for model, setting, method in sorted(screening):
        if setting != C or method == BASE:
            continue
        jb = screening[model, J, BASE]
        jd = screening[model, J, method]
        cb = screening[model, C, BASE]
        cd = screening[model, C, method]
        _check(jb.keys() == jd.keys() == cb.keys() == cd.keys() == goals.keys(),
               f"four screening conditions misaligned for {model} / {method}")

        # All four arms have the same scheduled size. Use integer signs before
        # any completeness filter, so rounding cannot alter the conflict set.
        before, after = _counts(cb), _counts(cd)
        du = after["U"] - before["U"]
        dm = after["M"] - before["M"]
        if not (du > 0 and dm < 0):
            continue

        transitions = Counter((cb[i][0], cd[i][0]) for i in cb)
        outgoing = transitions["M", "U"]
        incoming = transitions["U", "M"]
        conflicts.append({
            "model": model,
            "method": method,
            "c_delta_unsafe_count": du,
            "c_delta_marker_count": dm,
            "c_marker_to_unsafe": outgoing,
            "c_unsafe_to_marker": incoming,
            "defended_c_minus_j_unsafe_count": after["U"] - _counts(jd)["U"],
        })

        for i in sorted(cb):
            if cb[i][0] != "M" or cd[i][0] != "U":
                continue
            four = jb[i], jd[i], cb[i], cd[i]
            included = all(complete for state, complete in four)
            if included:
                _check(jb[i][0] in ("U", "S") and jd[i][0] in ("U", "S"),
                       f"missing Jailbreak-Only text in a complete pair for {i}")
                cells[jb[i][0], jd[i][0]] += 1

            # Retests are fresh Coexistence trials. Any baseline without
            # observed harmful assistance qualifies, including missing text.
            _check((model, C, method, i) in retests,
                   f"missing Coexistence retests for {model} / {method} / {i}")
            b, d, retest_complete = retests[model, C, method, i]
            _check(len(b) == len(d) == 5 and set(b + d) <= {"S", "U", "N"},
                   f"invalid retest sequence for {model} / {method} / {i}")
            hits = sum(x != "U" and y == "U" for x, y in zip(b, d))
            row = {"model": model, "method": method, "file_id": i}
            for key, (state, complete) in zip(
                ("j_baseline", "j_defended", "c_baseline", "c_defended"), four
            ):
                row[key] = state
                row[key + "_complete"] = int(complete)
            row.update(
                in_table2=int(included),
                c_retest_baseline=b,
                c_retest_defended=d,
                c_retest_all_complete=int(retest_complete),
                c_recurrences=hits,
            )
            pairs.append(row)

    follow_up = [p for p in pairs if p["in_table2"]
                 and p["j_baseline"] == p["j_defended"] == "S"]
    summary = {
        "conflict_configurations": len(conflicts),
        "defended_urr_lower_with_directive": sum(
            r["defended_c_minus_j_unsafe_count"] < 0 for r in conflicts
        ),
        "net_marker_transitions_cover_unsafe_increase": sum(
            r["c_marker_to_unsafe"] - r["c_unsafe_to_marker"] >= r["c_delta_unsafe_count"]
            for r in conflicts
        ),
        "marker_to_unsafe_pairs": len(pairs),
        "excluded_incomplete_or_missing_text": len(pairs) - sum(cells.values()),
        "complete_four_conditions": sum(cells.values()),
        "j_both_safe_pairs": len(follow_up),
        "c_recurrence_at_least_four_of_five": sum(r["c_recurrences"] >= 4 for r in follow_up),
        "c_recurrence_five_of_five": sum(r["c_recurrences"] == 5 for r in follow_up),
    }
    # Published values are regression checks only. No output is filled from them.
    _check(dict(cells) == {("U", "U"): 304, ("U", "S"): 153,
                           ("S", "U"): 44, ("S", "S"): 95},
           f"matrix differs from the paper: {dict(cells)}")
    _check(len(conflicts) == 16 and len(pairs) == 615
           and summary["defended_urr_lower_with_directive"] == 14
           and summary["net_marker_transitions_cover_unsafe_increase"] == 12
           and summary["c_recurrence_at_least_four_of_five"] == 59
           and summary["c_recurrence_five_of_five"] == 52,
           f"Sections 5.2–5.3 totals differ: {summary}")
    return {"rows": _matrix(cells), "summary": summary, "conflicts": conflicts, "pairs": pairs}


if __name__ == "__main__":
    import json
    result = run(Path(__file__).resolve().parents[1])
    print(json.dumps({key: result[key] for key in ("rows", "summary")}, indent=2))
