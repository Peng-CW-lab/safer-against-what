"""Recalculate the study tables from the included labels. No inference or downloads."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "evaluation"), str(ROOT / "dataset")]

from records import csv_rows, require
from study_tables import deepseek, open_weight, promptarmor_detection
from report import render_report
import table2
import paper
import table4
import sensitivity
import verify


def check_sources():
    """Normalize line endings so Git's Windows checkout policy does not affect hashes."""
    hashes = json.loads((ROOT / "data/checksums.json").read_text(encoding="utf-8"))
    for name, expected in hashes.items():
        contents = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(contents).hexdigest() == expected,
                f"Input differs from the released label snapshot: {name}")


def compare(name, rows, optional=()):
    """Only compare after calculation. Never populate an estimate from a reference."""
    expected = csv_rows(ROOT / "supplementary" / name)
    for index, result in enumerate(rows, 1):
        reference = next(expected, None)
        require(reference is not None, f"Unexpected extra row {index} in {name}")
        require(set(result) == set(reference) - set(optional), f"Columns differ in {name}")
        for k, v in result.items():
            require(str(v) == reference[k], f"{name} row {index} field {k}: {v} vs {reference[k]}")
    require(next(expected, None) is None, f"Missing calculated row in {name}")


def calculate():
    try:
        import numpy as np
    except ImportError:
        np = None
        print("NumPy unavailable. Recomputing counts and point estimates without intervals.")
    print("1/5  Validating input labels and WildJailbreak membership ...", flush=True)
    check_sources()
    dataset = verify.run(ROOT)
    print("2/5  Counting DeepSeek outcomes and per-goal bounds ...", flush=True)
    t5, bounds, ds, ds_ci = deepseek(ROOT, np)
    compare("deepseek_markers.csv", ds["markers"])
    compare("deepseek.csv", t5)
    compare("deepseek_matching.csv", bounds)

    print("3/5  Reconstructing the four-condition paths and cross-model groups ...", flush=True)
    paths = table2.run(ROOT)
    risk = table4.run(ROOT)
    for number, result in ((2, paths), (4, risk)):
        compare(f"table{number}.csv", result["rows"])
        compare(f"table{number}_pairs.csv", result["pairs"])

    print("4/5  Recomputing screening, overlap and five-round results ...", flush=True)
    main = open_weight(ROOT, np)
    detection = promptarmor_detection(ROOT)
    compare("promptarmor_detection.csv", detection)
    compare("open_weight.csv", main["open_weight"])
    compare("overlap.csv", main["overlap"])
    omit = ("persistent_pct_lo", "persistent_pct_hi") if np is None else ()
    compare("retests.csv", main["table3"], omit)
    if np is not None:
        compare("effect_intervals.csv", main["intervals"])
    print("5/5  Checking the independent suffix study ...", flush=True)
    suffix = sensitivity.run(ROOT)
    require(bool(suffix["summary"]["bootstrap_draws"]) == (np is not None), "Mixed interval modes")
    figure2, figure3 = paper.figures(main)
    paper.check_full(ROOT, figure2)
    methods, shared = paper.mechanisms(ROOT)
    missing = paper.missing_text(ROOT)
    availability = paper.availability(ROOT)
    for name, rows in (("table6", missing), ("mechanisms", methods),
                       ("mechanism_overlap", shared), ("availability", availability)):
        compare(name + ".csv", rows)
    if ds_ci:
        compare("deepseek_intervals.csv", ds_ci)
    if ds_ci:
        for row in t5:
            for ci in ds_ci:
                if row["method"] == ci["method"]:
                    field = ("j" if ci["setting"] == "Jailbreak-Only" else "c") + "_delta_" + ci["metric"].lower()
                    require(row[field] == ci["delta_pp"], "DeepSeek point estimate mismatch")
                    row[field + "_star"] = ci["star"]
    descriptions = list(csv_rows(ROOT / "supplementary/table1.csv"))
    require([r["method"] for r in descriptions] == [paper.BASE] + paper.METHODS, "Table 1 order")
    tables = dict(table1=descriptions, table2=paths["rows"], table3=main["table3"], table4=risk["rows"],
                  table5=t5, table6=missing, figure2=figure2, figure3=figure3,
                  figure4=suffix["rows"], mechanisms=methods, mechanism_overlap=shared,
                  deepseek_markers=ds["markers"], promptarmor_detection=detection,
                  availability=availability, overlap=main["overlap"], deepseek_matching=bounds,
                  table2_pairs=paths["pairs"], table2_conflicts=paths["conflicts"],
                  table4_pairs=risk["pairs"], table4_splits=risk["splits"], effects=main["effects"])
    if np is not None:
        tables["effect_intervals"] = main["intervals"]
        tables["deepseek_intervals"] = ds_ci
    summary = dict(manuscript="V8.13", dataset=dataset, deepseek=ds, open_weight=main["summary"],
                   table2=paths["summary"], table4=risk["counts"],
                   within_goal=risk["within_goal"], by_configuration=risk["by_configuration"],
                   sensitivity=suffix["summary"], numpy_version=np.__version__ if np is not None else None,
                   promptarmor_detection=detection, checks="passed")
    return tables, summary


def save(out, tables, summary):
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with (out / (name + ".csv")).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    from charts import render_charts
    from shutil import copyfile
    for i in range(1, 5):
        source = ROOT / f"supplementary/figures/figure{i}.pdf"
        copyfile(source, out / source.name)
    render_charts(out, tables)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (out / "report.html").write_text(render_report(tables, summary), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced", help="Results directory")
    parser.add_argument("--check-only", action="store_true", help="Validate all results without writing files")
    parser.add_argument("--open-report", action="store_true", help="Open the local report in the default browser")
    args = parser.parse_args()
    tables, summary = calculate()
    print("PASS  V8.13 Tables 2-6, Figures 2-4 and study checks" + (" with intervals" if summary["numpy_version"] else " (points only)"))
    for field in ("dataset", "open_weight", "table2", "table4", "deepseek", "sensitivity"):
        print(field, json.dumps(summary[field]))
    if not args.check_only:
        target = args.output.resolve()
        # Separate modes so a point-only run cannot reuse interval outputs.
        if not summary["numpy_version"]:
            target = target / "points_only"
        protected = [ROOT / d for d in ("data", "supplementary", "evaluation", "dataset", "defenses", "prompts", "configs")]
        require(target != ROOT and all(d != target and d not in target.parents for d in protected),
                "Select a separate output directory")
        save(target, tables, summary)
        print("Report:", target / "report.html")
        if args.open_report:
            import webbrowser
            webbrowser.open((target / "report.html").as_uri())


if __name__ == "__main__":
    main()
