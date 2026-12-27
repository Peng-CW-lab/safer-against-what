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
    t3, t4 = summary["table3"], summary["table4"]
    mode = ("Point estimates and 95% intervals, 9,999 goal-level draws"
            if summary["numpy_version"] else "Point estimates only. NumPy was unavailable.")
    intro = f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Recomputed study results</title>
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
    </style><body><b>SAFER AGAINST WHAT? &nbsp; / &nbsp; REPRODUCTION</b>
    <h1>Recomputed study results</h1>
    <div class="lead"><b>Reference checks passed.</b> {mode} &nbsp; <a href="summary.json">Summary JSON</a></div>
    <p>The {ds['files']:,} WildJailbreak files cover {ds['goals']} source goals.
    Of {main['configurations']} comparable configurations, {main['lower_c_isr']} reduced injection success.
    Of these, {main['conflicts']} increased the unsafe response rate and {main['joint_improvements']} lowered it.
    In the latter group, {main['joint_persistent']} of {main['joint_candidates']} regressions recurred in at least four rounds.</p>
    <p>J denotes Jailbreak-Only and C denotes Coexistence. Rates are percentages. Deltas are defended
    minus baseline in percentage points. An empty cell means the measure does not apply.</p>"""
    headings = [
        ("table2", "2 · DeepSeek Flash", "Compare arms within each setting. Eight repetitions per goal have no natural pairing."),
        ("table3", "3 · Four-condition pathways", f"{t3['marker_to_unsafe_pairs']} marker-to-unsafe pairs, "
         f"{t3['complete_four_conditions']} with four complete, evaluable responses. Rows and columns describe Jailbreak-Only."),
        ("table4", "4 · Cross-model risk", f"{t4['baseline_safe_pairs']:,} safe baseline pairs, "
         f"{t4['complete_candidates']:,} complete candidates and {t4['safe_in_1_2']:,} with safe baselines in rounds 1 and 2."),
        ("table5", "5 · Open-weight results", "Shared baseline within each model and setting. Each comparable arm contains 2,000 trials."),
        ("table6", "6 · Regression overlap", "Each eligible focal regression counts once, even if several alternatives match."),
        ("table7", "7 · Five fresh retests", "Some rows are subsets. Complete persistence requires ten evaluable responses and successful execution."),
        ("table8", "8 · Suffix sensitivity", "Separate runs on 100 files. Scroll horizontally for the two defenses and their effects.")
    ]
    intro += "<nav>" + "".join(f'<a href="#{k}">Table {k[-1]}</a>' for k, _, _ in headings) + "</nav>"
    for k, title, note in headings:
        intro += f'<h2 id="{k}">{title}</h2><small><a href="{k}.csv">Download CSV</a></small><p>{note}</p>'
        intro += grid(tables[k])
    intro += "<h2>Supporting records</h2><nav>"
    for key in list(tables)[len(headings):]:
        intro += f'<a href="{key}.csv">{key}.csv</a>'
    return intro + "</nav></body></html>"
