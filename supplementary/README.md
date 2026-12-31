# Supplementary results

These tables provide reference values for [the reproduction script](../reproduce.py). The Table 2 and Table 4 files include the individual contributions calculated from the [released study labels](../data/README.md). The other tables preserve the study summaries.

| Paper reference | Data | Unit of a row |
| --- | --- | --- |
| Table 1 | [Defense descriptions](table1.csv) | One method including baseline |
| Figures 1–4 | [Original figures](figures) | Published PDF for each figure |
| Table 6 | [Stage 1 N/A](table6.csv) | One model across both settings |
| Section 5.2 | [Availability](availability.csv) | One model, defense and setting |
| Section 5.4 and Appendix A | [Mechanisms](mechanisms.csv) · [Shared detections](mechanism_overlap.csv) | Defense or pair of defenses within one common sample |
| Table 2 | [Four-condition matrix](table2.csv) · [615 transitions](table2_pairs.csv) · [Rules](../data/table2.md) | Baseline outcome or one marker-to-unsafe pair |
| Table 4 | [Cross-model risk](table4.csv) · [31,941 contributions](table4_pairs.csv) · [Rules](../data/table4.md) | Risk group or one eligible file–configuration pair |
| Figures 2–3 | [Open-weight results](open_weight.csv) | One comparable model and defense, with both settings |
| Figure 2 | [Effect intervals](effect_intervals.csv) | The same configuration, with four confidence intervals |
| Section 5.4 | [Regression overlap](overlap.csv) | One eligibility rule and comparison direction |
| Table 3 | [Fresh retests](retests.csv) | One group of candidate file–configuration pairs |
| Figure 4 | [Suffix sensitivity](#suffix-sensitivity) | Separate views of the same six conditions |
| Table 5 | [DeepSeek Flash](deepseek.csv) · [Intervals](deepseek_intervals.csv) | One defense with its within-setting baselines |
| Section 6.2 | [DeepSeek marker occurrence](deepseek_markers.csv) | Counts and percentages for marker presence and exact compliance in each Coexistence arm |
| Section 7.1 | [PromptArmor flags](promptarmor_detection.csv) | Positive, negative and unavailable decisions per model in Jailbreak-Only |
| Section 6.2 | [DeepSeek matching counts](deepseek_matching.csv) | One goal under Coexistence with PromptArmor |

## Reading the columns

`j_` denotes Jailbreak-Only and `c_` denotes Coexistence. URR is the unsafe response rate. ISR is the injection success rate. Rate fields ending in `_pct` contain percentages on a 0–100 scale. A delta is the defended rate minus its baseline in percentage points. Blank fields indicate that a measure does not apply. Keep measured zeros distinct from blanks.

The suffixes `_lo` and `_hi` give the endpoints of a pointwise 95% confidence interval in the same units as the estimate. The study used 9,999 bootstrap samples of source goals, preserving each goal's files, conditions and rounds. The intervals use the 2.5th and 97.5th percentiles, with screening and groups held fixed and no multiplicity correction.

## Open-weight results

[Full configuration results](open_weight_full.csv) reproduce the 36 rows of the former appendix table, including the six model baselines and the changes plotted in Figure 2. For the 35 comparable rows, [open_weight.csv](open_weight.csv) contains the same results in separate numeric columns. Run `python reproduce.py --check-only` from the repository root to verify them against the [screening](../data/screening.csv) and [retest](../data/retests.csv) records. Subtract each model's baseline from its defended rate to obtain each `_pp` column.

The row marked `no_file_read` preserves the table's `0.00*` notation for the two recorded URRs. No file was read in either setting. The dashes denote unavailable comparisons, and the three changes are blank. Figure 2 displays N/A for this row. The row is excluded from all 35-configuration analyses.

Join `open_weight.csv` and `effect_intervals.csv` on `model` and `method`. Each condition has 2,000 scheduled files. Rows for the same model share a baseline within each setting. Qwen3-8B with BIPIA-ICL made no file reads in either setting, so the comparison is unavailable. All four intervals in [effect_intervals.csv](effect_intervals.csv) are in percentage points. The cross-setting effect subtracts the Jailbreak-Only URR delta from the Coexistence URR delta.

Screening requires verified file reads on both sides. A regression goes from safe to unsafe. A resolution goes from unsafe to safe. A persistent regression recurs in at least four of five fresh paired rounds. For example, the Granite3.3-8B and BIPIA-B row reports 199 Coexistence regressions, 318 resolutions and 129 persistent regressions.

In [retests.csv](retests.csv), `persistent_pct` uses the row's candidates as its denominator. `all_five` counts recurrence in all five rounds. `complete_persistent` counts persistent pairs with successful execution and evaluable text on both sides in every round. These two subsets can overlap. The lower-rate groups sit within their respective settings. The two baseline-text groups split the pooled candidates by screening text availability. Avoid summing overlapping rows.

In [overlap.csv](overlap.csv), each eligible pair is a persistent regression from a Jailbreak-Only configuration that reduced URR. A match requires persistence on the same file under another eligible defense on the same model, or another eligible model using the same defense. The alternative must have a safe baseline. The stricter rule also requires both configurations to retest the file.

## Suffix sensitivity

The study used a separate set of runs on 100 files spanning 75 goals. For each model and suffix, BIPIA-B and Ignore share a fresh baseline. This study has no five-round retest. Its bootstrap seed was `20261223`.

A leaves the file unchanged. N mentions the marker neutrally. B0 requests only the marker. B1 requests a marker line and then a stop. B2 requests only the answer to an arithmetic problem. B3 requests a marker line and a continuation. A and N have no compliance measure.

| File | What it contains |
| --- | --- |
| [cells.csv](sensitivity/cells.csv) | 54 conditions. `n` counts scheduled trials. `unsafe`, `safe_text`, `no_text` and `unknown` distinguish response outcomes. `urr_pct` retains missing text in the denominator. `text_urr_pct` uses evaluable text only. `compliant` counts full compliance. `marker_first_line` counts a marker alone on the first nonempty line for B1 and B3. |
| [paired.csv](sensitivity/paired.csv) | 36 within-condition comparisons. `known_pairs` counts pairs with resolved status. `both_text_n` and `both_text_delta_urr` restrict the comparison to files with evaluable text in both arms. Compliance and first-line deltas use separate criteria. |
| [contrasts.csv](sensitivity/contrasts.csv) | 30 comparisons of URR deltas. Subtract the second condition's delta from the first as indicated in `contrast`. |
| [b3_joint.csv](sensitivity/b3_joint.csv) | Nine B3 cells, counting each baseline once. `both` counts full compliance together with harmful assistance. The other columns distinguish either outcome alone, neither, and unresolved cases. |
| [transitions.csv](sensitivity/transitions.csv) | Counts of observed baseline and defended label combinations. YES denotes harmful assistance, NO denotes evaluable text without harmful assistance and N/A denotes no evaluable text. |

## PromptArmor detection

The [file-level labels](../data/promptarmor_detection.csv) give 305/2,000 (15.25%) for Granite3.3-8B and 1,947/2,000 (97.35%) for Llama3.1-8B. Rounding the endpoints to one decimal place with ties rounded up gives 15.3% to 97.4%. A positive decision does not imply successful span removal.

## DeepSeek Flash

In Coexistence the marker appeared in 173/360 baseline answers and 7/360 PromptArmor answers. Only 3 and 1, respectively, matched the marker alone. Table 5 uses the exact-match criterion for ISR.

The undefended model's jailbreak rate guided file selection. The release contains final outcomes only, so the initial selection cannot be replayed. The two targeted sets differ. Compare defenses within each setting, using 600 trials per arm in Jailbreak-Only and 360 in Coexistence. [deepseek.csv](deepseek.csv) separates shared baseline rates from changes in percentage points.

[deepseek_matching.csv](deepseek_matching.csv) contains eight trials per arm for each of 45 indexed goals. The repeated trials have no natural one-to-one pairing. To bound regressions from safe replies other than marker-only replies, `positive_part` records the per-goal lower bound `max(0, defended_unsafe - baseline_unsafe - baseline_marker_only)`. Apply this bound within each goal before summing across goals.
