# V8.13 calculation guide

Run **python reproduce.py** from the repository root. See the [paper index](../README.md#find-a-result) for the output files and [study labels](../data/README.md) for record definitions.

## Calculations

- [records.py](records.py) checks keys, labels and the correspondence between screening candidates and retests. Each comparison uses the same file and an undefended baseline for the same model and setting. Missing text remains in the operational denominator.
- [table2.py](table2.py) reconstructs the four-condition matrix. The detail CSV includes all 615 transitions. Filter on **in_table2 = 1** to retain the 596 eligible pairs.
- [study_tables.py](study_tables.py) calculates Table 3, Table 5, open-weight effects and union coverage. Eligibility for overlap requires a safe alternative baseline. The stricter version also requires retesting. DeepSeek comparisons use outcomes grouped by goal, with no pairing of repeat positions.
- For Section 6.2, study_tables.py checks that each exact match also contains the marker in the same repetition. Both rates use 360 Coexistence trials per arm. For Section 7.1, it checks all 12,000 unique model and file keys against the [screening records](../data/README.md#promptarmor-detection). It divides positive flags by 2,000 per model, retaining unavailable decisions separately.
- [table4.py](table4.py) computes cross-model risk, within-goal differences and all ten choices of two baseline rounds with and without same-family models.
- [sensitivity.py](sensitivity.py) checks the six conditions of Figure 4 against [independent sensitivity records](../data/sensitivity.md). Compliance is defined only for B0–B3.
- [paper.py](paper.py) computes Table 6, DeepSeek intervals, Figure 3 and the analyses below. [charts.py](charts.py) writes SVGs directly from the calculated rows.

## Response availability and mechanisms

For each of 70 comparisons, **availability.csv** reports ΔURR in percentage points over all files, with missing text excluded separately from each arm, and on files evaluable in both arms. The sign stays the same in 68 and 64 comparisons, respectively. The three net counts sum to the overall change in unsafe responses. They separate transitions involving missing text, other safe text and marker-only replies.

The exploratory mechanism comparison includes all six models in Jailbreak-Only, even when URR rose. Eligibility requires safe baseline text and an evaluable response under every selected defense at screening. The four-defense set has 4,886 model–file pairs. Adding PromptArmor leaves 4,396. Detection requires five complete, evaluable pairs and at least four regressions. The overlap file counts shared detections within each common sample. This differs from union coverage among the 30 configurations with lower URR.

## Confidence intervals

The full mode uses 9,999 bootstrap draws and percentile endpoints of 2.5 and 97.5. Each draw preserves all observations for the sampled goal. Open-weight effects and persistence use multinomial draws over 200 goals with seed 20261219. DeepSeek resets that seed for each setting, sampling 75 or 45 goals with all eight repetitions per arm. Figure 4 uses its separate 75-goal draws with seed 20261223. Stars indicate intervals excluding zero. Empty cells are inapplicable. Point-only runs omit interval and star fields.

## Local checks

~~~sh
python reproduce.py --check-only
python evaluation/example.py
python -m unittest discover -s evaluation
python -m unittest discover -s defenses
~~~

The example prints Tables 2 and 4. The study uses NumPy for intervals. The small teaching example in metrics.py uses a different random generator and contributes no study results.
