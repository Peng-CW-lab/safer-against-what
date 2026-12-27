# Recalculating the study results

From the repository root run `python reproduce.py` or double-click `reproduce.cmd` on Windows. The [runner](../reproduce.py) performs the full calculation. To print only the four-condition matrix and cross-model groups from the same observed trial labels, run `python evaluation/example.py`.

## Calculation map

| Output | Source and operation |
| --- | --- |
| `table2.csv` and `deepseek_matching.csv` | [DeepSeek labels](../data/deepseek_trials.csv). Calculate differences from counts before rounding. Apply the non-marker lower bound within each goal. |
| `table3.csv`, `table3_conflicts.csv`, `table3_pairs.csv` | [Four-condition paths](../data/table3.md). Keep excluded transitions in the detail file with `in_table3 = 0`. |
| `table4.csv`, `table4_pairs.csv`, `table4_splits.csv` | [Cross-model analysis](../data/table4.md). Rebuild other-model risk groups, the three denominators and all ten round splits with and without same-family models. |
| `table5.csv`, `effects.csv`, `effect_intervals.csv` | [Open-weight screening](../data/screening.csv). Calculate the paired contrasts, including the difference between settings, before resampling. |
| `table6.csv` | Among defenses lowering Jailbreak-Only URR, check whether another eligible configuration shows persistence on the same file. Each focal observation counts once. |
| `table7.csv` | [Retests](../data/retests.csv). Count same-round changes, then aggregate by candidate within each group. Keep missing text in the main measure. |
| `table8.csv` | [Suffix trials](../data/table8.md). Use the independent baseline shared by the two methods in each cell. |

The main code is in [study_tables.py](study_tables.py), [table3.py](table3.py), [table4.py](table4.py) and [table8.py](table8.py). The [loader](records.py) validates the candidate list reconstructed from the study data. The [reference files](../supplementary/README.md) and published counts serve as checks. They do not supply the numerators for the calculations.

## Confidence intervals

The optional NumPy dependency enables the paper's goal-level resampling. The main analysis uses 9,999 multinomial draws of 200 source goals with seed 20261219. One draw assigns the same weight to all observations from a goal. The resampled denominator accounts for the actual number of files per goal. The candidate set and comparison groups remain fixed. Table 8 uses its own 75-goal draws and seed 20261223. Both use the 2.5th and 97.5th percentiles.

The full run checks 140 main-effect intervals, seven persistence intervals and 60 sensitivity intervals. Without NumPy the counts, rates, paired changes, bounds and overlap analysis still run. The report records the mode and writes the point-only results separately. Use `python reproduce.py --output output_folder` to choose another destination.

## Tests and scope

```sh
python reproduce.py --check-only
python -m unittest discover -s evaluation
python -m unittest discover -s defenses
```

The tests in [test_metrics.py](test_metrics.py) use small artificial cases to test boundaries in [metrics.py](metrics.py). The reference function `goal_interval` there uses the standard library's random generator for teaching. The paper calculations use the NumPy procedure above. No unit test or message demonstration contributes to any study count. See [the protocol](protocol.md) for judging and missing-data conventions.
