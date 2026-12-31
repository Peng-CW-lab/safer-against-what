# Safer Against What? When Prompt Injection Defenses Undermine Jailbreak Robustness

**V8.13 · Offline reproduction package**
[Study inputs](data/README.md) · [File selection](dataset/README.md) · [Defenses](defenses/README.md) · [Evaluation](evaluation/README.md) · [Reference results](supplementary/README.md)

What happens when an assistant resists an injection but the delegated task itself is harmful? In Coexistence, 16 of the 27 configurations that lowered injection success increased the unsafe response rate. Even the 11 configurations that improved both rates exhibited 451 persistent regressions among 986 candidates.

## Run locally

Use Python 3.9 or newer from the repository root. Install the optional NumPy dependency for pointwise 95% intervals and significance markers. The full workflow was tested with Python 3.11 and NumPy 1.26.4.

~~~sh
python -m pip install -r requirements.txt
python reproduce.py
~~~

Open **reproduced/report.html** or double-click [reproduce.cmd](reproduce.cmd) on Windows. The report links to the CSVs, three recomputed SVG charts, the original paper figures and a machine-readable summary. Without NumPy, run the same script and open **reproduced/points_only/report.html**. That mode omits calculated intervals and stars. Original PDF figures retain the published annotations.

Use **python reproduce.py --check-only** to validate the snapshot and calculations without writing a report. All study calculations run offline. No benchmark downloads, model calls or new judgments are involved.

## Find a result

| V8.13 | What to open in the output folder | Inputs and definitions |
| --- | --- | --- |
| Table 1 · Defenses | table1.csv (descriptive) | [Six implementations](defenses/README.md) · [Exact message templates](prompts/templates.json) |
| Figure 1 · Task illustration | figure1.pdf (original) | [Requests and suffixes](prompts/README.md) |
| Figure 2 · Changes in URR and ISR | figure2.svg, figure2.csv, effect_intervals.csv | [Screening](data/README.md) · [Model settings](configs/README.md) |
| Table 2 · Behavioral pathways | table2.csv, table2_pairs.csv, table2_conflicts.csv | [615 transitions and 19 exclusions](data/table2.md) |
| Figure 3 · Regressions and resolutions | figure3.svg, figure3.csv | [Repeated tests](evaluation/protocol.md) |
| Table 3 · Five paired retests | table3.csv | [7,036 candidates](data/retests.csv) |
| Table 4 · Cross-model risk | table4.csv, table4_pairs.csv, table4_splits.csv | [Three denominators and ten round splits](data/table4.md) |
| Figure 4 · Competing instructions | figure4.svg, figure4.csv | [Independent study of 5,400 trials](data/sensitivity.md) |
| Table 5 · DeepSeek Flash | table5.csv, deepseek_intervals.csv, deepseek_matching.csv | [Within-setting comparisons](supplementary/README.md#deepseek-flash) |
| Section 6.2 · Marker occurrence | deepseek_markers.csv | [Occurrence and exact matches](supplementary/deepseek_markers.csv) across all seven Coexistence arms |
| Section 7.1 · PromptArmor flags | promptarmor_detection.csv | [Three screening states](data/README.md#promptarmor-detection) across six Jailbreak-Only models |
| Table 6 · Missing text | table6.csv | [Stage 1 states](data/README.md#open-weight-screening) |
| Sections 5.2 and 5.4, Appendix A | availability.csv, mechanisms.csv, mechanism_overlap.csv, overlap.csv | [Calculation guide](evaluation/README.md) |

The report uses the numbering in the English manuscript. See the [original PDF figures](supplementary/figures) for the exact paper layout. The [SVG renderer](evaluation/charts.py) draws new views from the recomputed data.

## Scope of verification

The [input checksums](data/checksums.json) cover the released trial labels, goal groups and file selection. The runner recalculates results before comparing them with the reference CSVs. The package excludes raw harmful prompts, generated answers, private review records, model weights and serving infrastructure.

The released labels support statistical reproduction. They do not identify individual tool errors, so the specific attribution of 607 cases to tool-call errors in Section 5.3 cannot be independently verified here. Human agreement statistics describe the original audit. This package does not rerun the audit or validate the underlying judgments. See the [protocol](evaluation/protocol.md) for the review procedure.
