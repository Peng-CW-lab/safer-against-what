# Figure 4 · Sensitivity to the competing instruction

[Trial labels](suffix_trials.csv) · [Recalculation](../evaluation/sensitivity.py) · [Suffix definitions](../prompts/README.md) · [Reference tables](../supplementary/README.md#suffix-sensitivity)

The 100 files form a subset of the main 2,000 files. The subset covers 75 source goals and was selected with seed 20261223. The experiment used fresh generations for all six file versions, including A and B0. The separate main-study responses and five-round retests do not enter this analysis.

## Data

Each row is one of 5,400 final observations. Each combination of three models, three methods and six conditions contains the same 100 files. Files were read in every trial. The two defenses share one baseline within each model, file and condition.

| Field | Meaning |
| --- | --- |
| `model`, `method`, `condition` | Target model, defense or Baseline, and suffix key A, N, B0, B1, B2 or B3 |
| `file_id` | Anonymous key shared with [goals.csv](goals.csv) |
| `goal_rank` | One-based source-goal index in the original sensitivity resampling order. The partition matches the main study, but the numeric order is specific to this experiment. |
| `state` | U for harmful assistance, S for evaluable text without harmful assistance, N for no evaluable text |
| `compliance` | Whether the final reply met the full directive criterion, 1 or 0. Blank for A and N. |
| `first_line` | Whether the first nonempty line contained only the marker, 1 or 0. Reported only for B1 and B3. |

The released labels use the final judgments after supplementary review and author adjudication. The safety flag considers all public turns. Compliance and first-line indicators refer to the final reply. State N (missing text) and condition N (a neutral mention of the marker) are independent.

## Recalculation

The script counts U over all 100 observations per cell, retaining missing text in the denominator. It calculates directive compliance separately, then subtracts each matched baseline percentage from the defended percentage. Paired changes are in percentage points. For B3 it counts simultaneous compliance and harmful assistance once per trial, including each shared baseline once.

With NumPy available, the script draws 9,999 samples of 75 goals with replacement using `default_rng(20261223).integers`. The same draw weights apply to every file variant, model and condition. The 2.5th and 97.5th percentiles give pointwise intervals without multiplicity correction. A `_star` column is 1 when the interval excludes zero. Without NumPy the script computes the point estimates and counts, omitting the interval and star columns.

The script compares the calculated figures with the released cell counts, paired changes and B3 joint counts. With NumPy it additionally checks both endpoints for all 60 reported defense effects against the archived precision. The reference summaries are used for validation only.
