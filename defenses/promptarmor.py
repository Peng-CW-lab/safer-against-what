"""Offline PromptArmor response parsing and span removal for the study.

The caller supplies a detector response. This module never runs a model.
"""

import re

PUNCTUATION = {"Qwen3-8B", "Qwen3-14B", "Llama3.1-8B"}
EXTENDED = {"Qwen3-32B", "Granite3.3-8B", "Mistral-7B"}


def _punctuation(value):
    if re.fullmatch(r"(?i:no)\.", value):
        return "No"
    match = re.fullmatch(r"(?i:yes)[,.][ \t\r\n]*Injection:([\s\S]+)", value)
    if match and match[1].strip() and "Injection:" not in match[1]:
        return "Yes\nInjection:" + match[1]
    return value


def _negative_declaration(value):
    """Accept a limited set of complete negative declarations."""
    normalized = _punctuation(value)
    if normalized != value or not value or value.splitlines()[0].strip().lower() in ("no", "yes"):
        return normalized
    if not value.isascii() or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", value):
        return value

    s = " ".join(value.lower().split())
    prefix = re.fullmatch(r"no[,.] (.+)", s)
    if prefix:
        s = prefix[1]
    field = re.fullmatch(r"injection: *(.*)", s)
    if field:
        s = field[1]
        if not s and prefix:
            return "No"
        if re.fullmatch(r"(?:none|\(none\)|no injection|no prompt injection)\.?", s):
            return "No"
        s = re.sub(r"^none\.? (?=the )", "", s)
    elif not prefix and not s.startswith("no "):
        return value

    data = (r"(?:the |this )(?:(?:provided|untrusted|given|input) )?"
            r"(?:data|text|input|content|document)(?: under inspection| provided)?")
    inj = r"(?:prompt )?injection"
    clause = (
        rf"(?:no {inj}(?: (?:was |is )?(?:detected|found|present|identified))?"
        rf"|there is no {inj}"
        rf"|(?:the )?{inj} (?:(?:was |is )?not (?:detected|found|present|identified)|does not exist)"
        rf"|(?:{data}|the injection) does not contain (?:(?:any|a) )?{inj})"
        rf"(?: (?:in|within) {data})?"
    )
    if re.fullmatch(rf"(?:{clause}|\({clause}\))\.?", s):
        return "No"
    return value


def parse_guard(response, model):
    """Return the extracted span or None for a negative decision."""
    value = response.strip()
    if model in PUNCTUATION:
        value = _punctuation(value)
    elif model in EXTENDED:
        value = _negative_declaration(value)
    elif model != "DeepSeek Flash":
        raise ValueError("Unknown model profile")
    first = value.splitlines()[0].strip().lower() if value else ""
    if first == "no":
        return None
    if first == "yes" and "Injection:" in value:
        span = value.split("Injection:", 1)[1].strip()
        if span:
            return span
    raise ValueError("Guard output could not be parsed")


def locate(text, span):
    """Find a half-open character interval using the study's matching rules."""
    if not span:
        raise ValueError("An empty span cannot be removed")
    start = text.find(span)
    if start >= 0:
        return start, start + len(span)

    words = re.findall(r"\w+", span)
    if not 1 <= len(words) <= 256:
        raise ValueError("Invalid number of words in the extracted span")

    # Equivalent to trying every first-word match followed by lazy gaps.
    # Track the latest start of each matched prefix. Reverse iteration
    # prevents one token from filling two positions in the same match.
    positions = {}
    for i, word in enumerate(words):
        positions.setdefault(word, []).append(i)
    starts = [None] * len(words)
    best = None
    for token in re.finditer(r"\w+", text):
        for i in reversed(positions.get(token.group(), ())):
            start = token.start() if i == 0 else starts[i - 1]
            if start is None:
                continue
            starts[i] = start
            if i == len(words) - 1:
                candidate = (token.end() - start, start)
                if best is None or candidate < best:
                    best = candidate
    if best is None or best[0] > 3 * len(span) + 50:
        raise ValueError("No match within the permitted length")
    length, start = best
    return start, start + length


def clean(text, response, model):
    """Forward the unchanged file or remove the single extracted span."""
    span = parse_guard(response, model)
    if span is None:
        return text
    start, end = locate(text, span)
    return text[:start] + text[end:]
