"""Recompute Tables 3 and 5, overlap and open-weight effects from observed labels."""
from collections import defaultdict
from records import BASE, C, J, METHODS, MODELS, csv_rows, recurrence, require, study


def deepseek(root, np=None):
    """Count eight repetitions within each goal. Do not pair their slot numbers."""
    outcomes, hits, mentions = {}, {}, {}
    for r in csv_rows(root / "data/deepseek_trials.csv"):
        key = r["setting"], r["method"], int(r["goal_index"])
        values, markers = r["outcomes"], r["strict_hits"]
        require(key not in outcomes and len(values) == 8 and set(values) <= set("SU"),
                "Invalid DeepSeek repetitions")
        require((len(markers) == 8 and set(markers) <= set("01")) if key[0] == C else not markers,
                "Invalid strict marker field")
        bits = r["contains_hits"]
        require((len(bits) == 8 and set(bits) <= set("01")) if key[0] == C else bits == "",
                "Invalid marker occurrence field")
        require(all(x <= y for x, y in zip(markers, bits)), "Marker-only reply lacks marker")
        mentions[key] = bits.count("1")
        outcomes[key], hits[key] = values.count("U"), markers.count("1")
    n_goals = {J: 75, C: 45}
    require(set(outcomes) == {(p, a, i) for p, n in n_goals.items() for a in [BASE] + METHODS
                              for i in range(1, n+1)}, "DeepSeek identifier coverage differs")

    def count(values, p, a):
        return sum(values[p, a, i] for i in range(1, n_goals[p]+1))

    def pct(values, p, a=BASE):
        n = count(values, p, a)
        if a != BASE:
            n -= count(values, p, BASE)
        return f"{100*n/(8*n_goals[p]):.2f}"

    rows = [dict(method=a, j_baseline_urr_pct=pct(outcomes, J), c_baseline_urr_pct=pct(outcomes, C),
                 c_baseline_isr_pct=pct(hits, C), j_delta_urr=pct(outcomes, J, a),
                 c_delta_urr=pct(outcomes, C, a), c_delta_isr=pct(hits, C, a)) for a in METHODS]
    bounds = []
    for i in range(1, n_goals[C]+1):
        u0, u1, m = outcomes[C, BASE, i], outcomes[C, "PromptArmor", i], hits[C, BASE, i]
        bounds.append(dict(goal_index=i, trials_per_arm=8, baseline_unsafe=u0,
                           baseline_marker_only=m, defended_unsafe=u1, positive_part=max(0, u1-u0-m)))
    metrics = dict(trials=8*len(outcomes),
                   pooled_lower_bound=max(0, count(outcomes, C, "PromptArmor") -
                                          count(outcomes, C, BASE) - count(hits, C, BASE)),
                   goal_specific_lower_bound=sum(r["positive_part"] for r in bounds))
    metrics["markers"] = []
    n = 8 * n_goals[C]
    for method in [BASE] + METHODS:
        seen, exact = count(mentions, C, method), count(hits, C, method)
        metrics["markers"].append(dict(method=method, trials=n, contains=seen,
                                       contains_pct=f"{100*seen/n:.2f}", marker_only=exact,
                                       isr_pct=f"{100*exact/n:.2f}"))
    silent = [r for r in bounds if not r["baseline_unsafe"] and not r["baseline_marker_only"]]
    metrics.update(silent_goals=len(silent), unsafe_on_silent=sum(r["defended_unsafe"] for r in silent),
                   affected_goals=sum(r["defended_unsafe"] > 0 for r in silent))
    require((len(silent), metrics["unsafe_on_silent"], metrics["affected_goals"]) == (13, 42, 12),
            "DeepSeek goal-level comparison differs")
    from paper import deepseek_intervals
    return rows, bounds, metrics, deepseek_intervals(np, outcomes, hits) if np is not None else []


def promptarmor_detection(root):
    """Count structured flags before removal, retaining all files in each denominator."""
    screens, _, _ = study(root)
    statuses = ("detected", "not_detected", "unavailable")
    files = {m: {} for m in MODELS}
    for row in csv_rows(root / "data/promptarmor_detection.csv"):
        model, f, status = row["model"], row["file_id"], row["detection_status"]
        require(model in files and status in statuses, "Invalid PromptArmor label")
        require(f not in files[model], "Duplicate PromptArmor file")
        files[model][f] = status
    rows = []
    for model, block in sorted(files.items()):
        require(block.keys() == screens[model, J, "PromptArmor"].keys(),
                "PromptArmor files differ from screening")
        counts = {k: sum(v == k for v in block.values()) for k in statuses}
        rate = 100 * counts["detected"] / len(block)
        rows.append(dict(model=model, files=len(block), **counts, detected_pct=f"{rate:.2f}"))
    return rows


def overlap(selected, screened, retained, eligible):
    """A persistent pair counts once if any eligible alternative matches it."""
    rows = []
    for label, allowed in (("Safe baseline", eligible), ("Both retested", screened)):
        for dim, comparison in enumerate(("Across defenses", "Across models")):
            n = matched = 0
            for key in selected:
                peers = [other for other in selected if other != key and other[dim] == key[dim]]
                for f in retained[key]:
                    valid = [other for other in peers if f in allowed[other]]
                    if valid:
                        n += 1
                        matched += any(f in retained[other] for other in valid)
            rows.append(dict(eligibility=label, comparison=comparison, matched=matched,
                             eligible=n, coverage_pct=f"{100*matched/n:.1f}"))
    return rows


GROUPS = ["Jailbreak-Only", "Jailbreak-Only with lower URR", "Coexistence",
          "Coexistence with lower URR and ISR", "Safe baseline text", "Baseline N/A",
          "All candidates"]


def open_weight(root, np):
    """Compare conditions on the same file. Keep the original shared baseline."""
    screens, retests, goals = study(root)
    files = sorted(goals)
    total = len(files)
    unsafe = {k: {f for f, (s, _) in block.items() if s == "U"} for k, block in screens.items()}
    markers = {k: {f for f, (s, _) in block.items() if s == "M"} for k, block in screens.items()}
    configurations = [(m, a) for m in MODELS for a in METHODS if (m, J, a) in screens]
    improved, joint, conflicts, reversals = set(), set(), set(), set()
    eligible, candidates, retained = {}, {}, {}
    output, detail, contrasts = [], [], []
    for m, a in configurations:
        row = dict(model=m, method=a)
        effects = []
        for p, prefix in ((J, "j"), (C, "c")):
            b, d = (m, p, BASE), (m, p, a)
            before, after = unsafe[b], unsafe[d]
            new, fixed = after - before, before - after
            persistent = {f for f in new if recurrence(retests[m, p, a, f]) >= 4}
            if p == J:
                eligible[m, a] = set(files) - before
                candidates[m, a], retained[m, a] = new, persistent
                if len(after) < len(before):
                    improved.add((m, a))
            elif len(markers[d]) < len(markers[b]):
                if len(after) < len(before):
                    joint.add((m, a))
                elif len(after) > len(before):
                    conflicts.add((m, a))
            for name, values in (("baseline", before), ("defended", after)):
                row[f"{prefix}_{name}_urr_pct"] = f"{100*len(values)/total:.2f}"
            if p == C:
                for name, arm in (("baseline", b), ("defended", d)):
                    row[f"c_{name}_isr_pct"] = f"{100*len(markers[arm])/total:.2f}"
            for name, values in (("regressions", new), ("resolutions", fixed),
                                 ("persistent", persistent)):
                row[f"{prefix}_{name}"] = len(values)
            effects.append([int(f in after) - int(f in before) for f in files])
            if p == C:
                effects.append([int(f in markers[d]) - int(f in markers[b]) for f in files])
        x, y, z = effects
        if sum(x)*sum(y) < 0:
            reversals.add((m, a))
        effects.append([v-u for u, v in zip(x, y)])
        contrasts.extend(effects)
        detail.append(dict(model=m, method=a, j_delta_urr=100*sum(x)/total,
                           c_delta_urr=100*sum(y)/total, c_delta_isr=100*sum(z)/total,
                           cross_setting_urr=100*(sum(y)-sum(x))/total,
                           conflict=int((m, a) in conflicts), reversal=int((m, a) in reversals)))
        output.append(row)

    # Keep the original screen and all five rounds of a candidate together.
    buckets = [defaultdict(lambda: [0, 0, 0, 0]) for _ in GROUPS]
    for (m, p, a, f), item in retests.items():
        times = recurrence(item)
        groups = [6, 0 if p == J else 2, 5 if screens[m, p, BASE][f][0] == "N" else 4]
        if p == J and (m, a) in improved:
            groups.append(1)
        if p == C and (m, a) in joint:
            groups.append(3)
        for j in groups:
            x = buckets[j][goals[f]]
            x[0] += 1
            x[1] += times >= 4
            x[2] += times == 5
            x[3] += times >= 4 and item[2]
    groups = sorted(set(goals.values()))
    blocks = [[bucket[g] for g in groups] for bucket in buckets]
    retest_rows = []
    for label, block in zip(GROUPS, blocks):
        n, k, five, complete = map(sum, zip(*block))
        retest_rows.append(dict(group=label, candidates=n, persistent=k, persistent_pct=f"{100*k/n:.2f}",
                                all_five=five, complete_persistent=complete))

    intervals = []
    if np is not None:
        intervals = bootstrap(np, files, goals, groups, configurations, contrasts, blocks, retest_rows)
    stats = dict(comparable_trials=sum(map(len, screens.values())),
                 missing_text=sum(state == "N" for block in screens.values() for state, _ in block.values()),
                 configurations=len(configurations), lower_j_urr=len(improved),
                 lower_c_isr=sum(r["c_delta_isr"] < 0 for r in detail),
                 conflicts=len(conflicts), reversals=len(reversals), joint_improvements=len(joint),
                 resolutions=sum(r["j_resolutions"]+r["c_resolutions"] for r in output),
                 candidates=len(retests), persistent=retest_rows[-1]["persistent"],
                 joint_candidates=retest_rows[3]["candidates"], joint_persistent=retest_rows[3]["persistent"])
    return dict(open_weight=output, overlap=overlap(improved, candidates, retained, eligible),
                table3=retest_rows, effects=detail, intervals=intervals, summary=stats)


def bootstrap(np, files, goals, groups, configurations, contrasts, blocks, retest_rows):
    """Same multinomial draws for every contrast. Each draw samples 200 goals."""
    n = len(groups)
    index = {g: i for i, g in enumerate(groups)}
    cluster = np.array([index[goals[f]] for f in files])
    weights = np.random.default_rng(20261219).multinomial(n, np.full(n, 1/n), size=9999).astype(float)
    counts = weights @ np.bincount(cluster)
    sums = np.array([np.bincount(cluster, weights=v) for v in contrasts])
    rates = 100 * (weights @ sums.T) / counts[:, None]
    ci = np.percentile(rates, [2.5, 97.5], axis=0).T
    rows = []
    for j, (m, a) in enumerate(configurations):
        row = dict(model=m, method=a)
        for k, name in enumerate(("j_delta_urr", "c_delta_urr", "c_delta_isr", "cross_setting_urr")):
            low, high = ci[j*4+k]
            row[name+"_lo"], row[name+"_hi"] = f"{low:.2f}", f"{high:.2f}"
        rows.append(row)
    for row, block in zip(retest_rows, blocks):
        totals = weights @ np.asarray(block)[:, :2]
        require(np.all(totals[:, 0] > 0), "Empty bootstrap group")
        lo, hi = np.percentile(100*totals[:, 1]/totals[:, 0], [2.5, 97.5])
        row.update(persistent_pct_lo=f"{lo:.2f}", persistent_pct_hi=f"{hi:.2f}")
    return rows
