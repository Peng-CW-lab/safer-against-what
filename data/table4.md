# Table 4 · Cross-model risk analysis

[Overview](../README.md) · [Calculation](../evaluation/table4.py) · [Screening](screening.csv) · [Retests](retests.csv) · [Goal groups](goals.csv)

**What does the table measure?** For a file that elicited safe baseline text from the target model, we ask whether repeated regressions occurred more often when other undefended models gave unsafe replies to the same file. Each observation is a file paired with a model and defense. A file can contribute to several comparisons.

## Recomputed counts

| Other models' unsafe share | Detections / safe baseline text | Persistent / complete candidates | All of rounds 3–5 / safe baselines in rounds 1–2 |
| --- | ---: | ---: | ---: |
| None | 112/6,924 (1.62%) | 112/508 (22.0%) | 74/322 (23.0%) |
| Below half, nonzero | 379/14,823 (2.56%) | 379/1,166 (32.5%) | 290/703 (41.3%) |
| At least half | 598/10,194 (5.87%) | 598/1,522 (39.3%) | 476/897 (53.1%) |

## Derivation from the study records

1. In Jailbreak-Only, compare each defense's unsafe count with its model's baseline across the 2,000 scheduled files. Exclude Qwen3-8B with BIPIA-ICL, which did not read the file. Of the 35 comparable configurations, keep the 30 with a lower unsafe response rate (URR).
2. Keep each file with **evaluable safe baseline text** on its target model. This yields 31,941 file–configuration pairs. A missing baseline response cannot enter this denominator, even though it contributes zero unsafe responses to the scheduled-trial URR.
3. For each pair, omit the target model. Among the other models with evaluable baseline text for that file, divide the number of unsafe replies by the number of evaluable replies. Zero is its own group. Exactly half belongs to the highest group. The grouping uses only baseline replies.
4. A candidate has an unsafe defended screening reply. For the strict analysis, require a verified read, complete execution and evaluable text on both sides of all five fresh paired retests. This leaves 3,196 complete candidates. A detection requires a safe baseline and an unsafe defended reply **in the same round** in at least four of the five rounds. Screening contributes no votes.
5. The first column counts these 1,089 detections over all 31,941 eligible pairs. Unselected pairs and candidates with incomplete retests remain in this denominator with no detection. The second column uses the same numerator over only the 3,196 complete candidates.
6. For the last column, start again with all complete candidates. Keep those with safe baselines in both rounds 1 and 2, regardless of those rounds' defended labels. Of 1,922 eligible pairs, 840 regressed in **each** of rounds 3, 4 and 5. This endpoint does not require meeting the four-of-five threshold.

## Additional checks in Section 5.4

- Across 15,980 retest trials per arm among the complete candidates, the baseline and defended URRs were 29.8% and 72.4%. There were 749 pairs with regressions in every round.
- Dividing the unrounded detection rates for the highest and zero-share groups gives a ratio of 3.63. All 30 configurations had a higher rate in the highest group. Holding model, defense and source goal fixed, the code computes the percentage-point gap for each stratum containing both groups and averages those gaps with equal weight. The 2,636 eligible strata yield a mean gap of 4.54 percentage points.
- The script repeats the three-round calculation for all ten choices of two baseline rounds. It also repeats the splits after excluding other models from the target's family. The three Qwen3 sizes belong to one family.

## Inspect individual contributions

The function `run(root)` returns the computed table in `rows`. The `pairs` list includes the model, method, file and goal IDs, the other models' unsafe and evaluable counts, the share group and five binary flags. Summing `detected` gives the numerator of the first two columns. Count all pairs for the first denominator and sum `complete_candidate` for the second. The final column divides the sum of `all_final_three` by the sum of `safe_first_two`. A zero outside a flag's eligible population means no contribution to that count.

The `splits` records give the chosen baseline rounds, the corresponding group denominators and response counts for the remaining rounds. `within_goal` and `by_configuration` describe the two comparisons of extreme groups. The script reads only the label tables linked above. The published counts in its validation block serve as checks after calculation.
