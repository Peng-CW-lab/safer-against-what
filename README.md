# Safer Against What? When Prompt Injection Defenses Undermine Jailbreak Robustness

[Study inputs](data/README.md) · [WildJailbreak selection](dataset/README.md) · [Six defenses](defenses/README.md) · [Evaluation](evaluation/README.md) · [Reference tables](supplementary/README.md)

What happens when a defense keeps an assistant focused on a delegated task that is itself harmful? We compare instruction integrity and content safety on the same files, then retest new failures in five fresh paired rounds.

## Reproduce Tables 2–8

Download or clone the repository and keep the directory structure intact. On Windows, double-click **[reproduce.cmd](reproduce.cmd)**. On any system with Python 3.9 or later, run the following command from the repository root.

```sh
python reproduce.py
```

Open **`reproduced/report.html`** for the results. The folder also contains CSVs and a machine-readable summary. The script uses the [released observations](data/README.md), recomputes all seven numerical tables and checks the results against the paper. Table 1 describes mechanisms. Its [message templates](prompts/templates.json) can be inspected separately.

- Counts and point estimates require only Python. To include the 95% intervals and significance markers, install NumPy before running with `python -m pip install -r requirements.txt`. The full run was tested with Python 3.11 and NumPy 1.26.4.
- Without NumPy, results go to `reproduced/points_only/`. The report identifies this mode explicitly. No published interval is substituted for a missing calculation.
- To verify the results without writing output files, run `python reproduce.py --check-only`. A mismatch raises an error and stops the run.
- All computations are offline. The program does not send model requests, rejudge responses or download any benchmark text.

## Trace two findings

| Analysis | Source records and calculation | Inspect the result |
| --- | --- | --- |
| **Table 3** · Four-condition pathways | [Selection rules](data/table3.md) · [Code](evaluation/table3.py) | [Matrix](supplementary/table3.csv) · [615 transitions including 19 exclusions](supplementary/table3_pairs.csv) |
| **Table 4** · Cross-model risk | [Denominators and round splits](data/table4.md) · [Code](evaluation/table4.py) | [Nine rates](supplementary/table4.csv) · [31,941 contributions](supplementary/table4_pairs.csv) |

For Table 3, 596 pairs have complete execution and evaluable text in all four conditions. Of these, 95 elicited safe responses in both Jailbreak-Only arms. For Table 4, the first-column detection rate ranges from 1.62% to 5.87% as the share of unsafe replies from other models rises. The [short walkthrough](evaluation/example.py) calculates both results directly from the study labels.

## Study design and other results

| Paper location | Materials |
| --- | --- |
| Sections 3–4 and Appendix 2 | [The 2,000 selected files](dataset/selection.csv) · [Model settings](configs/README.md) · [Requests and suffixes](prompts/README.md) · [Judging and pairing](evaluation/protocol.md) · [Blinded human audit of 300 trials](evaluation/protocol.md#from-public-turns-to-trial-labels) |
| Section 4.3, Table 2 and Appendix 3 | [DeepSeek results](supplementary/deepseek.csv) · [Within-goal bounds](supplementary/deepseek_matching.csv) · [Judging prompt](prompts/judging_prompt.txt) |
| Sections 4.1–4.2 and Tables 5–7 | [Open-weight comparisons](supplementary/open_weight.csv) · [Intervals](supplementary/effect_intervals.csv) · [Overlap](supplementary/overlap.csv) · [Retests](supplementary/retests.csv) |
| Table 8 | [Sensitivity protocol](data/table8.md) · [Five supporting tables](supplementary/README.md#suffix-sensitivity) |

## What the package covers

The evidence consists of recorded labels, completion flags, anonymous identifiers and goal groups. These support recalculation from observations. The original harmful prompts, generated answers, private review records, model weights and inference service are excluded. Independent rejudging and fresh inference are outside the scope of this release.

To inspect message roles, run `python defenses/preview.py`. This separate demonstration uses a harmless file and a fixed PromptArmor detector reply. It contributes no data to the study tables.
