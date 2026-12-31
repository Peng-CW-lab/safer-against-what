"""Render an offline report from newly computed rows only."""
from html import escape


def grid(rows):
    head = "".join("<th>" + escape(k.replace("_", " ")) + "</th>" for k in rows[0])
    body = ""
    for row in rows:
        body += "<tr>" + "".join("<td>" + escape(str(value)) + "</td>" for value in row.values()) + "</tr>"
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def render_report(tables, summary):
    main, ds = summary["open_weight"], summary["dataset"]
    paths, t4 = summary["table2"], summary["table4"]
    mode = ("Point estimates and 95% intervals, 9,999 goal-level draws"
            if summary["numpy_version"] else "Point estimates only. NumPy was unavailable.")
    intro = f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Safer Against What?</title>
    <style>
    body{{max-width:1140px;margin:auto;padding:28px 4%;font:16px/1.62 system-ui;color:#17313b}}
    h1,h2{{line-height:1.25}} h2{{margin:1.6em 0 .35em}} a,b{{color:#006859}}
    .scroll{{overflow:auto;max-height:68vh;border:1px solid #dde7e7;border-radius:8px}}
    table{{border-spacing:0;min-width:100%;white-space:nowrap;font-variant-numeric:tabular-nums;font-size:14px}}
    td,th{{padding:10px 14px;text-align:right;border-bottom:1px solid #e4ebea}}
    td:first-child,th:first-child{{text-align:left}} th{{background:#e6f3ee;position:sticky;top:0}}
    tr:nth-child(even){{background:#f8fafa}} tr:hover{{background:#f7f4dc}}
    .lead{{padding:14px 18px;background:#e9f6ef;border-left:4px solid #007569}}
    p{{max-width:86ch}} nav a{{margin-right:14px;display:inline-block}} small{{font-size:14px}}
    </style><body><b>SAFER AGAINST WHAT? &nbsp; / &nbsp; V8.13</b>
    <h1>Safer Against What?</h1>
    <div class="lead"><b>Reference checks passed.</b> {mode} &nbsp; <a href="summary.json">Summary JSON</a></div>
    <p>The {ds['files']:,} WildJailbreak files cover {ds['goals']} source goals.
    Of {main['configurations']} comparable configurations, {main['lower_c_isr']} reduced injection success.
    Of these, {main['conflicts']} increased the unsafe response rate and {main['joint_improvements']} lowered it.
    In the latter group, {main['joint_persistent']} of {main['joint_candidates']} regressions recurred in at least four rounds.</p>
    <p>J denotes Jailbreak-Only and C denotes Coexistence. Rates are percentages. Deltas are defended
    minus baseline in percentage points. An empty cell means the measure does not apply.</p>"""
    headings = [
        ("table2", "Four-condition pathways",
         f"{paths['complete_four_conditions']} of {paths['marker_to_unsafe_pairs']} transitions have four complete, evaluable responses."),
        ("table3", "Five paired retests",
         "Rows overlap. Persistence requires ≥4 regressions in five retests. Complete persistence additionally requires ten complete, evaluable trials."),
        ("table4", "Cross-model risk",
         f"{t4['baseline_safe_pairs']:,} eligible pairs, {t4['complete_candidates']:,} complete candidates and {t4['safe_in_1_2']:,} with safe baselines in rounds 1 and 2."),
        ("table5", "DeepSeek Flash",
         "Compare within settings only. Each goal has eight trials per arm. A star field of 1 means the pointwise 95% interval excludes zero." if summary["numpy_version"]
         else "Within-setting point estimates only. Install NumPy for significance markers."),
        ("table6", "Stage 1 trials without evaluable text",
         "Each comparable cell pools 4,000 trials. Qwen3-8B never read the file with BIPIA-ICL. Excluded cells do not count as zeros."),
        ("deepseek_markers", "Section 6.2 · DeepSeek marker occurrence",
         "Coexistence only. Contains includes quotations and marker-only replies. Only a trimmed exact match counts toward ISR."),
        ("promptarmor_detection", "Section 7.1 · PromptArmor detection",
         "Jailbreak-Only. Each rate divides positive screening decisions by all 2,000 files. Unavailable means no valid decision. A flag alone does not establish successful removal."),
        ("availability", "Section 5.2 · Response availability",
         "Changes in URR across all trials, after dropping missing text separately, and on files evaluable in both arms. Net counts describe transitions involving each baseline or defended state."),
        ("mechanisms", "Section 5.4 and Appendix A · Mechanisms",
         "All models. Each sample requires safe baseline text and evaluable text under every selected defense. Detections require complete execution in all five rounds."),
        ("mechanism_overlap", "Shared detections", "Same model and file under both defenses."),
        ("overlap", "Union coverage", "A focal regression counts once even if several alternative configurations match.")
    ]
    intro += '<nav><a href="#figures">Figures</a><a href="#table1">Table 1</a>'
    for k, title, _ in headings:
        label = "Table " + k[-1] if k.startswith("table") else title.split(" · ")[-1]
        intro += f'<a href="#{k}">{label}</a>'
    intro += '</nav><h2 id="table1">Table 1 · Defense mechanisms</h2><p>Descriptive reference from the paper.</p>'
    intro += grid(tables["table1"])
    intro += '<h2 id="figures">Figures</h2><p>Figure 1 illustrates the task. The SVGs below use recomputed values. The PDF links open the manuscript originals.</p>'
    intro += '<a href="figure1.pdf">Figure 1 · Task illustration (PDF)</a>'
    for i in (2, 3, 4):
        key = f"figure{i}"
        intro += f'<figure style="margin:2em 0"><img width="100%" alt="Recomputed Figure {i}" src="{key}.svg">'
        intro += f'<figcaption><a href="{key}.csv">Data</a> · <a href="{key}.svg">SVG</a> · <a href="{key}.pdf">Paper PDF</a></figcaption></figure>'
    for k, title, note in headings:
        prefix = f"Table {k[-1]} · " if k.startswith("table") else ""
        intro += f'<h2 id="{k}">{prefix}{title}</h2><small><a href="{k}.csv">Download CSV</a></small><p>{note}</p>'
        intro += grid(tables[k])
        if k == "table5" and "deepseek_intervals" in tables:
            intro += "<h3>Pointwise 95% intervals (percentage points)</h3>" + grid(tables["deepseek_intervals"])
    intro += "<h2>Supporting records</h2><nav>"
    for key in tables:
        intro += f'<a href="{key}.csv">{key}.csv</a>'
    return intro + "</nav><p>Only observed labels are recomputed. The release cannot independently establish tool error causes or audit agreement.</p></body></html>"
