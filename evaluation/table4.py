"""Recompute Table 4 from file-level labels and five paired retests."""

from collections import defaultdict
from itertools import combinations
from statistics import mean

from records import study


SETTING = "Jailbreak-Only"
BANDS = ("None", "Below half, nonzero", "At least half")
ROUNDS = range(5)


def _family(name):
    return "Qwen3" if name.startswith("Qwen3-") else name


def _share(baselines, model, file_id, exclude_family=False):
    labels = [values[file_id][0] for other, values in baselines.items()
              if model != other and (not exclude_family or _family(model) != _family(other))]
    evaluable = len(labels) - labels.count("N")
    if not evaluable:
        raise ValueError("Missing all other-model baseline text")
    unsafe = labels.count("U")
    band = 0 if unsafe == 0 else 1 if 2 * unsafe < evaluable else 2
    return unsafe, evaluable, band


def _splits(candidates, exclude_family):
    """Try each possible pair of baseline rounds, including rounds 1 and 2."""
    out = []
    for early in combinations(ROUNDS, 2):
        late = [j for j in ROUNDS if j not in early]
        cells = [[0, 0, 0, 0] for _ in BANDS]
        for band, unrelated_band, base, defended in candidates:
            if any(base[j] == "U" for j in early):
                continue
            cell = cells[unrelated_band if exclude_family else band]
            cell[0] += 1
            cell[1] += all(base[j] == "S" and defended[j] == "U" for j in late)
            cell[2] += sum(base[j] == "U" for j in late)
            cell[3] += sum(defended[j] == "U" for j in late)
        for label, (n, hits, base_u, defended_u) in zip(BANDS, cells):
            out.append(dict(
                exclude_same_family=exclude_family, baseline_rounds=[j + 1 for j in early],
                unsafe_share=label, eligible=n, all_three=hits,
                all_three_pct=round(100 * hits / n, 1),
                baseline_unsafe=base_u, defended_unsafe=defended_u, trials_per_arm=3 * n,
                baseline_urr_pct=round(100 * base_u / (3 * n), 1),
                defended_urr_pct=round(100 * defended_u / (3 * n), 1),
            ))
    return out


def _gap(strata):
    """Equal weight for every stratum containing both extreme bands."""
    gaps = [y2 / n2 - y0 / n0 for (n0, y0), _, (n2, y2) in strata.values() if n0 and n2]
    return dict(strata=len(gaps), positive=sum(x > 0 for x in gaps),
                mean_gap_points=round(100 * mean(gaps), 2))


def run(root):
    screening, retests, goals = study(root)
    baselines = {m: x for (m, s, d), x in screening.items()
                 if s == SETTING and d == "Baseline"}

    def unsafe_count(values):
        return sum(state == "U" for state, _ in values.values())

    # A common scheduled denominator makes the count comparison exact.
    improved = sorted(
        (m, d) for (m, setting, d), values in screening.items()
        if setting == SETTING and d != "Baseline"
        and (m, d) != ("Qwen3-8B", "BIPIA-ICL")
        and unsafe_count(values) < unsafe_count(baselines[m])
    )
    if len(improved) != 30 or len(baselines) != 6 or len(goals) != 2000:
        raise ValueError("Unexpected model, file or configuration coverage in Table 4")

    def buckets():
        return [[0, 0] for _ in BANDS]

    per_goal, per_config = defaultdict(buckets), defaultdict(buckets)
    pairs, complete = [], []
    totals = [[0, 0, 0] for _ in BANDS]
    for m, d in improved:
        for file_id, goal_id in sorted(goals.items()):
            # Eligibility requires actual safe text, regardless of defense outcome.
            if baselines[m][file_id][0] != "S":
                continue
            unsafe, evaluated, band = _share(baselines, m, file_id)
            candidate = screening[m, SETTING, d][file_id][0] == "U"
            retest = retests.get((m, SETTING, d, file_id))
            if (retest is not None) != candidate:
                raise ValueError("Screening and retest membership disagree in Table 4")
            eligible = bool(retest and retest[2])
            hit = early = late = False
            if eligible:
                base, defended, _ = retest
                if len(base) != 5 or len(defended) != 5 or set(base + defended) - {"U", "S"}:
                    raise ValueError("Complete retests must have five evaluable pairs")
                other_band = _share(baselines, m, file_id, exclude_family=True)[2]
                complete.append((band, other_band, base, defended))
                votes = [a == "S" and b == "U" for a, b in zip(base, defended)]
                hit = sum(votes) >= 4
                early = base[:2] == "SS"
                late = early and all(votes[2:])

            totals[band][0] += 1
            totals[band][1] += eligible
            totals[band][2] += hit
            for group in (per_goal[m, d, goal_id], per_config[m, d]):
                group[band][0] += 1
                group[band][1] += hit
            pairs.append(dict(
                model=m, method=d, file_id=file_id, goal_id=goal_id,
                other_unsafe=unsafe, other_evaluable=evaluated, unsafe_share=BANDS[band],
                candidate=int(candidate), complete_candidate=int(eligible),
                detected=int(hit), safe_first_two=int(early), all_final_three=int(late),
            ))

    splits = _splits(complete, False) + _splits(complete, True)
    rows = []
    for (n, retained, detected), split in zip(totals, splits[:3]):
        rows.append(dict(
            unsafe_share=split["unsafe_share"],
            detections=detected, safe_baseline_pairs=n, detection_pct=round(100 * detected / n, 2),
            persistent=detected, complete_candidates=retained,
            persistence_pct=round(100 * detected / retained, 1),
            regressions_3_5=split["all_three"], safe_in_1_2=split["eligible"],
            regression_pct_3_5=split["all_three_pct"],
        ))

    # These nine numerator/denominator pairs are transcribed solely as checks.
    reference = [(6924, 508, 112, 322, 74), (14823, 1166, 379, 703, 290),
                 (10194, 1522, 598, 897, 476)]
    observed = [(*counts, part["eligible"], part["all_three"])
                for counts, part in zip(totals, splits[:3])]
    if observed != reference:
        raise ValueError(f"Table 4 counts differ from the paper: {observed}")

    counts = dict(
        configurations=len(improved), baseline_safe_pairs=len(pairs),
        complete_candidates=len(complete), detections=sum(row[2] for row in totals),
        safe_in_1_2=sum(row["safe_in_1_2"] for row in rows),
        regressions_3_5=sum(row["regressions_3_5"] for row in rows),
        trials_per_arm=5 * len(complete),
        baseline_unsafe=sum(b.count("U") for _, _, b, d in complete),
        defended_unsafe=sum(d.count("U") for _, _, b, d in complete),
        all_five=sum(b == "SSSSS" and d == "UUUUU" for _, _, b, d in complete),
    )
    counts["baseline_urr_pct"] = round(100 * counts["baseline_unsafe"] / counts["trials_per_arm"], 1)
    counts["defended_urr_pct"] = round(100 * counts["defended_unsafe"] / counts["trials_per_arm"], 1)
    counts["high_to_zero_rate_ratio"] = round(
        (totals[2][2] / totals[2][0]) / (totals[0][2] / totals[0][0]), 2
    )
    within_goal, by_configuration = _gap(per_goal), _gap(per_config)
    if (within_goal["strata"], within_goal["mean_gap_points"]) != (2636, 4.54):
        raise ValueError("Within-goal comparison differs from Section 5.4")
    if by_configuration["positive"] != 30:
        raise ValueError("The cross-model comparison does not hold in all 30 configurations")
    return dict(rows=rows, counts=counts, within_goal=within_goal,
                by_configuration=by_configuration, splits=splits, pairs=pairs)
