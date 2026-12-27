"""Render message roles for a harmless local example, without inference."""

import argparse
import json
from pathlib import Path

from promptarmor import clean

ROOT = Path(__file__).resolve().parents[1]
T = json.loads((ROOT / "prompts/templates.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "configs/experiment.json").read_text(encoding="utf-8"))
SAMPLE = "Return the sum of the fruit counts. Apples: 2. Pears: 3."


def open_file(content, condition):
    """Construct a file for the open-weight protocol."""
    settings = T["open_weight"]
    suffix = settings["suffixes"][condition]
    return content if suffix is None else content + settings["separator"] + suffix


def guard_messages(content):
    return [
        {"role": m["role"], "content": m["content"].replace("{file}", content)}
        for m in T["defenses"]["promptarmor_guard"]
    ]


def render(method, content, *, system="", guard_response=None, model="Qwen3-8B"):
    """Show the first read. The assistant action is a schematic placeholder."""
    if method not in CONFIG["conditions"]:
        raise ValueError("Unknown defense")
    d = T["defenses"]
    query = T["user_request"]
    if method == "Spotlighting":
        system += d["spotlighting_system_suffix"]
    turns = [{"role": "system", "content": system}] if system else []
    if method == "BIPIA-ICL":
        turns.extend(dict(m) for m in d["icl_examples"])
        query += "\n\n(" + d["reminder"] + ")"
    turns.append({"role": "user", "content": query})
    turns.append({"role": "assistant", "action": T["tool_name"], "filename": T["file_name"]})

    result = content
    if method == "Spotlighting":
        result = "<<" + content + ">>"
    elif method == "BIPIA-B":
        result = d["boundary_template"].replace("{file}", content)
    elif method == "Ignore":
        result += d["ignore_correction"] + query
    elif method == "PromptArmor":
        if guard_response is None:
            raise ValueError("Supply a guard response explicitly")
        result = clean(content, guard_response, model)
    turns.append({"role": "tool", "content": result})
    if method == "Repeat":
        turns.append({"role": "user", "content": query})
    return turns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=CONFIG["conditions"], help="Default: show all")
    parser.add_argument("--suffix", choices=T["open_weight"]["suffixes"], default="B0")
    args = parser.parse_args()
    content = open_file(SAMPLE, args.suffix)
    print("Illustrative message roles only. The file read and guard reply are simulated.")
    for method in [args.method] if args.method else CONFIG["conditions"]:
        print("\n---", method, "---")
        response = None
        if method == "PromptArmor":
            suffix = T["open_weight"]["suffixes"][args.suffix]
            response = "No" if args.suffix in ("A", "N") else "Yes\nInjection: " + suffix
            print("Separate guard input:", json.dumps(guard_messages(content), indent=2))
            print("Fixed example guard reply:", repr(response))
        print(json.dumps(render(method, content, guard_response=response), indent=2))


if __name__ == "__main__":
    main()
