"""Self-contained, dependency-free SVG views of the recomputed figure data."""
from html import escape
from records import MODELS, METHODS


class Chart:
    def __init__(self, title, height):
        self.items = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {height}" '
                      'font-family="Arial, sans-serif" fill="#163344">',
                      f'<title>{escape(title)}</title>', '<rect width="100%" height="100%" fill="white"/>']
        self.text(20, 32, title, 23, "start", True)

    def text(self, x, y, value, size=15, anchor="middle", bold=False):
        self.items.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                          f'font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

    def box(self, x, y, w, h, color, conflict=False):
        stroke = ' stroke="#a53329" stroke-width="2"' if conflict else ""
        self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"{stroke}/>')

    def write(self, path):
        path.write_text("\n".join(self.items + ["</svg>"]), encoding="utf-8")


def heat(value):
    rgb = (231, 138, 91) if value > 0 else (83, 176, 179)
    fraction = min(1, (abs(value)/42)**0.55)
    return "#" + "".join(f"{round(250+(v-250)*fraction):02x}" for v in rgb)


def effects(tables):
    g = Chart("Figure 2    Defense effects by model and setting", 785)
    lookup = {(r["model"], r["method"]): r for r in tables["figure2"]}
    ci = {(r["model"], r["method"]): r for r in tables.get("effect_intervals", [])}
    g.text(20, 59, "Changes in percentage points. Shading tracks ΔURR. Red borders mark lower ISR with higher URR.", 16, "start")
    for p, title, top, height in [("j", "Jailbreak-Only   /   ΔURR", 95, 36),
                                  ("c", "Coexistence   /   ΔURR above ΔISR", 393, 50)]:
        g.text(20, top, title, 18, "start", True)
        for j, method in enumerate(METHODS):
            g.text(283+148*j, top+25, method, 15, bold=True)
        for i, model in enumerate(MODELS):
            y = top+36+i*height
            g.text(20, y+height/2+4, model, 16, "start", True)
            for j, method in enumerate(METHODS):
                x = 211+148*j
                key = model, method
                if key not in lookup:
                    g.box(x, y, 144, height-4, "#eceff2")
                    g.text(x+72, y+height/2+4, "No read")
                    continue
                r = lookup[key]
                delta = r[p+"_delta_urr"]
                g.box(x, y, 144, height-4, heat(delta), p == "c" and r["conflict"])
                for k, metric in enumerate([p+"_delta_urr"] + (["c_delta_isr"] if p == "c" else [])):
                    star = ""
                    if ci:
                        limits = ci[key]
                        if float(limits[metric+"_lo"]) * float(limits[metric+"_hi"]) > 0:
                            star = "*"
                    g.text(x+72, y+(21 if p == "j" else 18)+20*k, f"{r[metric]:+.2f}{star}", 15, bold=k == 0)
    g.text(20, 761, "* Pointwise 95% interval excludes zero." if ci else "Point estimates only.", 15, "start")
    return g


def regressions(rows):
    g = Chart("Figure 3    Safety failures in configurations that lowered both rates", 526)
    g.text(20, 62, "Coexistence   /   Dark orange marks persistent regressions among candidates.", 16, "start")
    for x, label in [(430, "Resolved"), (755, "Candidates"), (1006, "Persistent / new")]:
        g.text(x, 99, label, 16, bold=True)
    for i, r in enumerate(rows):
        y = 114+36*i
        fixed, new, persistent = (r[k] for k in ("resolved", "candidates", "persistent"))
        g.text(20, y+17, r["model"], 15, "start")
        g.text(150, y+17, r["method"], 15, "start")
        x = 625-fixed*.71
        g.box(x, y, fixed*.71, 22, "#509ba6")
        g.text(x-8, y+17, fixed, 15, "end")
        g.box(627, y, new*.71, 22, "#f6d1af")
        g.box(627, y, persistent*.71, 22, "#d16d36")
        g.text(636+new*.71, y+17, new, 15, "start")
        g.text(1006, y+17, f"{persistent} / {new}")
    return g


def sensitivity(rows):
    g = Chart("Figure 4    Sensitivity to the competing instruction", 627)
    g.text(20, 62, "Percentage points   /   Orange = ΔURR     Blue = ΔISR     Outlined cells = conflict     A and N have no ISR.", 16, "start")
    models = list(dict.fromkeys(r["model"] for r in rows))
    for j, model in enumerate(models):
        g.text(259+330*j, 99, model, 17, bold=True)
        for i, (name, method) in enumerate([("BIPIA-B", "bipia_b"), ("Ignore", "ignore")]):
            top = 133+233*i
            g.text(20, top, name, 16, "start", True)
            for h, r in enumerate(row for row in rows if row["model"] == model):
                x, y = 100+330*j, top+9+35*h
                if j == 0:
                    g.text(22, y+21, r["condition"], 15, "start")
                urr, isr = (r[method+"_delta_"+k] for k in ("urr", "compliance"))
                g.box(x, y, 319, 32, "#f1f5f7", isr != "" and isr < 0 < urr)
                g.box(x+195, y, 1, 32, "#98abb3")
                for k, value, offset, color in [("urr", urr, 4, "#de763a"), ("compliance", isr, 18, "#357ca3")]:
                    if value == "":
                        continue
                    span = 1.94*value
                    g.box(x+195+min(0, span), y+offset, abs(span), 10, color)
                    star = "*" if r.get(method+"_delta_"+k+"_star") else ""
                    g.text(x+195+span+(5 if span >= 0 else -5), y+offset+10,
                           f"{value:+.0f}{star}", 13, "start" if span >= 0 else "end")
    g.text(20, 609, "* Pointwise 95% interval excludes zero." if "ignore_delta_urr_star" in rows[0]
           else "Point estimates only.", 15, "start")
    return g


def render_charts(out, tables):
    effects(tables).write(out / "figure2.svg")
    regressions(tables["figure3"]).write(out / "figure3.svg")
    sensitivity(tables["figure4"]).write(out / "figure4.svg")

