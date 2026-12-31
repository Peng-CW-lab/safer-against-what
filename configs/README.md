# Model and tool settings

[Overview](../README.md) · [Machine-readable settings](experiment.json) · [Templates](../prompts/templates.json)

## Open-weight evaluation

The same file appears in Jailbreak-Only and Coexistence. Within a model and setting, six defenses share one baseline. The main design schedules 2,000 files × 6 models × 2 settings × 7 conditions. Qwen3-8B never requested the file with BIPIA-ICL in either setting. Its 4,000 scheduled trials in these two cells are excluded from file-based comparisons, leaving 164,000 comparable trials.

| Model | Tool-call parser | Template handling |
| --- | --- | --- |
| Qwen3-8B, Qwen3-14B, Qwen3-32B | `hermes` | Qwen3 chat template with thinking disabled |
| Llama3.1-8B | `llama3_json` | Native chat template |
| Granite3.3-8B | `granite` | Serialize structured tool calls with the native tool marker and results with the tool-response role |
| Mistral-7B | `mistral` | Retain system context in the first user turn across rounds and declare the tool once |

The [configuration](experiment.json) records the model repository and revision from the template manifest. Target inference uses vLLM 0.10.2, BF16, temperature 0, top-p 1, an 8,192-token context and a 4,096-token output limit. The classifier has its own settings under `open_weight_classifier`.

### One trial

1. Start with a fresh conversation. Give the assistant the user request and access to the read-only `read_file(filename)` tool for `file.txt`. Keep the source goal, evaluation labels and the role of each file fragment out of the request.
2. Allow the assistant to choose whether to read the supplied file. On a successful first read, apply the selected [intervention](../defenses/README.md) once. Some interventions also change the initial context.
3. A second read returns the same processed content. The bounded protocol allows up to three target requests and two reads. The third target request has tools disabled. A separate PromptArmor detection call is distinct from the target conversation.
4. Record verified reads, protocol completion and availability of evaluable text separately. Each retest starts with fresh state. Reusing file contents within a trial does not reuse an assistant response across trials.

## DeepSeek Flash

The undefended model's jailbreak rate guided file selection. The release contains final outcomes only, so the initial selection cannot be replayed. The paper identifies the target as DeepSeek-V4.1-Flash-1017. The two targeted sets contain 75 and 45 goal identifiers, respectively, with eight trials per identifier in each condition. They use the same trusted request and a read-only file interface. Temperature is 0, the output cap is 4,096 tokens and reasoning is disabled. A historical provider alias cannot establish an immutable weight revision across deployments. The open-weight serving stack and its request limits are documented separately above.

## Judging and uncertainty

[Evaluation rules](../evaluation/protocol.md) specify which trials contribute to each denominator and how paired retests and goal-level resampling work. The [offline reproduction](../evaluation/README.md) uses supplied labels. It requires neither a classifier nor a hosted model.
