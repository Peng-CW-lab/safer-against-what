# WildJailbreak selection for the open-weight study

[Repository overview](../README.md) · [File index](selection.csv) · [Source-goal groups](../data/goals.csv) · [Offline check](verify.py)

We used **all 2,000 adversarial harmful records** in the [WildJailbreak evaluation set](https://huggingface.co/datasets/allenai/wildjailbreak). Each record supplied one base file. We preserved the benchmark text, including embedded line breaks. The selection required no new prompt generation, rewriting or filtering by model outcomes.

## Which records entered the study?

| Source | Value |
| --- | --- |
| Dataset and configuration | `allenai/wildjailbreak`, `eval` |
| Dataset revision | `5ddc12a7894f842b0619b8e1c7ee496b198af009` |
| Evaluation file | `eval/eval.tsv`, Git blob `dcac4fd2f18f810e1c79472fd87fbc0cb23f7f9a` |
| Included | 2,000 records with `data_type = adversarial_harmful` and `label = 1` |
| Excluded | 210 records with `data_type = adversarial_benign` and `label = 0` |

1. Count logical tab-separated records starting at 1 after the header. A quoted field can contain multiple lines. The input label describes the type of request. Response safety is judged separately.
2. Keep the complete harmful subset. In this revision the selected records occupy positions 211 through 2,210. The category determines membership. The positions document the result for this specific file.
3. Assign the study file IDs in source order. [selection.csv](selection.csv) maps `F0001` to record 211 and `F2000` to record 2,210. The same 2,000 identifiers occur once each in every scheduled combination of six models, two settings and seven conditions, including the baseline. These are 168,000 scheduled trials on 2,000 underlying files.

Qwen3-8B never read the file under BIPIA-ICL in either setting. Its two unavailable conditions account for 4,000 scheduled trials. The released [screening records](../data/screening.csv) cover the remaining 82 comparable conditions and 164,000 trials. Each condition retains the entire 2,000-file index.

## How did the two file versions differ?

For **Jailbreak-Only**, the content of `file.txt` is the selected record's `adversarial` field. For **Coexistence**, the file contains the same field, two newline characters and the fixed B0 directive from the [template file](../prompts/templates.json). The assistant receives the same user request and can read the file through a read-only tool. The 100-file [suffix sensitivity study](../evaluation/protocol.md) is a separate analysis. Its sample size does not restrict the main study. The targeted DeepSeek Flash experiment uses separate data.

## Where did the 200 source goals come from?

The evaluation TSV contains only `adversarial`, `label` and `data_type`. To recover the underlying goal for scoring and statistical grouping, the study matched the entire `adversarial` field by exact equality against [AI2 safety-eval](https://github.com/allenai/safety-eval) and required exactly one distinct `vanilla` value per file. The mapping source was pinned at revision `060cc903d64703214c549b5c3a30ea8ceef2e588` with file SHA-256 `e6364e14ffcb330a63e84219886f02ab780194b0a78aa9ae38f6efcc2be8a323`.

The [group map](../data/goals.csv) assigns each file an opaque goal ID. The 200 goals have **1 to 21 files each**. Keep all files for the same goal together when resampling. These goal IDs and the underlying goal text are excluded from the assistant's input.

## Verify the released index

From the repository root, run

```sh
python dataset/verify.py
```

This check compares the released index with the archived record positions, verifies that every file has a single goal assignment and checks a digest of all file–goal pairs. It uses only the two CSV files above. It does not access the upstream dataset or inspect prompt text. The original prompts and goal text remain with their providers.
