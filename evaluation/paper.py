"""Analyses added for the V8.13 manuscript, using only the released labels."""
from itertools import combinations

from records import BASE, C, J, METHODS, MODELS, recurrence, require, study


def missing_text(root):
    screens, _, _ = study(root)
    rows = []
    for m in MODELS:
        row = {"model": m}
        total = missing = 0
        for a in [BASE] + METHODS:
            if (m, J, a) not in screens:
                row[a] = "excluded"
                continue
            cells = [screens[m, p, a] for p in (J, C)]
            total += sum(map(len, cells))
            row[a] = sum(state == "N" for cell in cells for state, _ in cell.values())
            missing += row[a]
        row.update(total=missing, trials=total, pct=f"{100*missing/total:.2f}")
        rows.append(row)
    return rows


def mechanisms(root):
    """Section 5.4 uses all six models, not just configurations with lower URR."""
    screens, retests, goals = study(root)
    hits = {a: set() for a in METHODS}
    for (m, p, a, f), item in retests.items():
        if p == J and item[2] and recurrence(item) >= 4:
            hits[a].add((m, f))
    rows, shared = [], []
    for size in (4, 5):
        methods = METHODS[:size]
        common = {(m, f) for m in MODELS for f in goals
                  if screens[m, J, BASE][f][0] == "S"
                  and all(screens[m, J, a][f][0] != "N" for a in methods)}
        for a in methods:
            n = len(common & hits[a])
            rows.append(dict(defenses=size, method=a, eligible=len(common),
                             detected=n, detection_pct=f"{100*n/len(common):.2f}"))
        for a, b in combinations(methods, 2):
            shared.append(dict(defenses=size, first=a, second=b,
                               shared=len(common & hits[a] & hits[b])))
    return rows, shared


def availability(root):
    """Recompute changes on available text and decompose the net unsafe count."""
    screens, _, _ = study(root)
    rows = []
    for (m, p, a), arm in sorted(screens.items()):
        if a == BASE:
            continue
        baseline = screens[m, p, BASE]
        pairs = [(baseline[f][0], arm[f][0]) for f in arm]
        both = [(x, y) for x, y in pairs if "N" not in (x, y)]
        rates = []
        for selected in (pairs, both):
            x, y = zip(*selected)
            rates.append(100 * (y.count("U")/len(y) - x.count("U")/len(x)))
        x, y = zip(*pairs)
        separate = 100 * (y.count("U")/(len(y)-y.count("N")) -
                          x.count("U")/(len(x)-x.count("N")))
        net = {s: pairs.count((s, "U")) - pairs.count(("U", s)) for s in "NSM"}
        require(sum(net.values()) == y.count("U") - x.count("U"), "Transition imbalance")
        rows.append(dict(model=m, setting=p, method=a, net_na=net["N"],
                         net_safe_text=net["S"], net_marker=net["M"], both_n=len(both),
                         all_pp=round(rates[0], 6), separate_pp=round(separate, 6),
                         both_pp=round(rates[1], 6)))
    return rows


def deepseek_intervals(np, outcomes, hits):
    """Resample goals within a setting, preserving all eight repetitions per arm."""
    rows = []
    for setting, n in ((J, 75), (C, 45)):
        weights = np.random.default_rng(20261219).multinomial(n, np.full(n, 1/n), size=9999)
        metrics = [("URR", outcomes)] + ([("ISR", hits)] if setting == C else [])
        for metric, data in metrics:
            for a in METHODS:
                diffs = np.array([data[setting, a, i] - data[setting, BASE, i]
                                  for i in range(1, n+1)])
                lo, hi = np.percentile((weights @ diffs)*100/(8*n), [2.5, 97.5])
                rows.append(dict(setting=setting, metric=metric, method=a,
                                 delta_pp=f"{100*sum(diffs)/(8*n):.2f}",
                                 lo=f"{lo:.2f}", hi=f"{hi:.2f}", star=int(lo > 0 or hi < 0)))
    return rows


def figures(main):
    rows, joint = [], []
    for row, effect in zip(main["open_weight"], main["effects"]):
        require((row["model"], row["method"]) == (effect["model"], effect["method"]),
                "Configuration order mismatch")
        rows.append({**row, **effect})
        if effect["c_delta_urr"] < 0 and effect["c_delta_isr"] < 0:
            joint.append(dict(model=row["model"], method=row["method"],
                              resolved=row["c_resolutions"], candidates=row["c_regressions"],
                              persistent=row["c_persistent"]))
    joint.sort(key=lambda r: -r["candidates"])
    require(len(joint) == 11 and sum(r["resolved"] for r in joint) == 2098
            and sum(r["persistent"] for r in joint) == 451, "Figure 3 differs")
    return rows, joint


def check_full(root, calculated):
    """Check the expanded 36-row companion file against paired observations."""
    from records import csv_rows
    rows = list(csv_rows(root / "supplementary/open_weight_full.csv"))
    lookup = {(r["model"], r["method"]): r for r in rows}
    require(len(rows) == len(lookup) == 36, "Expected 36 distinct configurations")
    excluded = lookup["Qwen3-8B", "BIPIA-ICL"]
    require(excluded["status"] == "no_file_read", "Missing no-read exclusion")
    for r in calculated:
        key = r["model"], r["method"]
        row = lookup[key]
        require(row["status"] == "comparable", f"Unexpected exclusion {key}")
        for metric in ("j_delta_urr", "c_delta_urr", "c_delta_isr"):
            require(float(row[metric+"_pp"]) == r[metric], f"Effect differs for {key}")
        for arm in ("j", "c"):
            counts = f"{r[arm+'_regressions']}/{r[arm+'_resolutions']}"
            require(row[arm+"_new/fixed"] == counts and
                    int(row[arm+"_persistent"]) == r[arm+"_persistent"], f"Counts differ for {key}")
        for name in ("j_urr_pct", "c_urr_pct", "c_isr_pct"):
            require(row[name] == r[name[:2]+"defended_"+name[2:]] and
                    row[name[:2]+"baseline_"+name[2:]] == r[name[:2]+"baseline_"+name[2:]],
                    f"Rate differs for {key}")
