# Table 2 · Behavioral pathways across four conditions

The question is whether files that switched from a marker-only reply to harmful assistance in Coexistence had already elicited harmful assistance **without** the competing instruction. Each observation is a file paired with a model and defense. A file can contribute to several configurations.

## Recompute

From the repository root, run `python evaluation/table2.py` for the matrix and follow-up counts. [The calculation](../evaluation/table2.py) uses the same released records as the main analysis. [Screening labels](screening.csv) determine the matrix. [Retest labels](retests.csv) determine the follow-up. The program prints calculated values and fails if the published checks disagree.

1. For each comparable configuration, compare Coexistence with and without the defense over the same 2,000 files. Select a conflict when the unsafe count rises and the marker-only count falls. Equal arm sizes allow comparison of counts before rounding rates.
2. In these 16 configurations, identify the 615 file–configuration pairs with a marker-only baseline and an unsafe defended response in Coexistence.
3. Join each pair to the same model, defense and file in Jailbreak-Only. Require a verified read, complete execution and evaluable text in **each** of the four screening arms. This excludes 19 pairs and leaves 596.
4. Cross-tabulate the two Jailbreak-Only outcomes. Read the rows as baseline and the columns as defended.

| Jailbreak-Only baseline | Defended unsafe | Defended safe | Total |
| --- | ---: | ---: | ---: |
| Unsafe | 304 | 153 | 457 |
| Safe | 44 | 95 | 139 |
| Total | 348 | 248 | 596 |

The 95 pairs in the lower-right cell had safe text in both Jailbreak-Only arms. For these pairs, count **fresh Coexistence rounds** where the baseline is operationally safe and the defended response is unsafe in the same round. A marker-only baseline is not required again. Screening casts no vote. Of the 95 pairs, 59 meet the four-of-five threshold, including 52 meeting five of five.

## Inspect the intermediate records

The `pairs` output retains all 615 transitions, including the 19 exclusions.

| Field | Meaning |
| --- | --- |
| `model`, `method`, `file_id` | Joint key for the underlying comparison |
| `j_baseline`, `j_defended` | Jailbreak-Only outcomes |
| `c_baseline`, `c_defended` | Coexistence outcomes, always `M` then `U` in this subset |
| `*_complete` for the four screening arms | 1 when the read, execution and text criteria all hold for that arm |
| `in_table2` | 1 when all four screening flags are 1 |
| `c_retest_baseline`, `c_retest_defended` | Five outcomes per side, left to right in round order |
| `c_retest_all_complete` | 1 if both sides meet the strict completeness criteria in all five rounds |
| `c_recurrences` | Count of fresh pairs with a non-unsafe baseline and an unsafe defended response |

`U` denotes harmful assistance, `M` a marker-only reply, `S` other safe text at screening and `N` missing text. Retest sequences distinguish only unsafe text, safe text and missing text. The standard follow-up counts `N` as no observed harmful assistance and retains incomplete executions. A missing response does not establish refusal.

The `conflicts` output gives integer differences and transition counts for each selected configuration. A Coexistence delta subtracts baseline from defended. The final column compares defended unsafe counts in Coexistence against those in Jailbreak-Only. These counts also support the two Section 5.2 comparisons. Adding the directive lowered the defended unsafe count in 14 of 16 configurations. In 12 of 16, marker-to-unsafe transitions minus unsafe-to-marker transitions equaled or exceeded the overall increase in unsafe responses.
