#!/usr/bin/env python3
"""Run the meta-prompt experiment against local Ollama models.

The script intentionally uses only the Python standard library. Outputs are raw text
artifacts so they can be diffed, reviewed and quoted byte-for-byte on qapractices.com.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API_URL = "http://localhost:11434/api/generate"

PLACEHOLDERS = {
    "testing_goal": "[ONE-SENTENCE TESTING GOAL]",
    "test_artifact": "[TEST CASES / TEST PLAN / AUTOMATION OUTLINE / BUG REPORT / OTHER]",
    "source_context": "[AUTHORITATIVE FACTS: requirements, acceptance criteria, UI behavior, API contracts, selectors, versions, logs, known risks]",
    "audience": "[WHO WILL USE THE ARTIFACT]",
    "output_contract": "[STRUCTURE, FIELDS, FORMAT, LENGTH]",
    "constraints": "[SAFETY, DATA, SCOPE, TOOLING RULES]",
    "verification_oracle": "[HOW A HUMAN OR SCRIPT WILL KNOW THE ARTIFACT IS CORRECT]",
    "max_prompt_words": "[MAX PROMPT WORDS]",
}

KEYS = {
    "Testing goal": "testing_goal",
    "Test artifact": "test_artifact",
    "Source context": "source_context",
    "Audience": "audience",
    "Output contract": "output_contract",
    "Constraints": "constraints",
    "Verification oracle": "verification_oracle",
    "Max prompt words": "max_prompt_words",
}


def parse_input(path: Path) -> dict[str, str]:
    values: dict[str, list[str]] = {}
    current: str | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        matched = False
        for label, key in KEYS.items():
            if raw.startswith(label + ":"):
                current = key
                values[key] = [raw.split(":", 1)[1].strip()]
                matched = True
                break
        if not matched and current:
            values[current].append(raw.rstrip())
    missing = [key for key in PLACEHOLDERS if key not in values]
    if missing:
        raise ValueError(f"{path} missing keys: {missing}")
    return {key: "\n".join(lines).strip() for key, lines in values.items()}


def fill_meta_prompt(template: str, values: dict[str, str]) -> str:
    filled = template
    for key, placeholder in PLACEHOLDERS.items():
        filled = filled.replace(placeholder, values[key])
    filled = filled.replace("[TEST ARTIFACT]", values["test_artifact"])
    leftover = re.findall(r"\[[A-Z][A-Z /,()\-\[\]]+\]", filled)
    if leftover:
        raise ValueError(f"unfilled placeholders remain: {leftover}")
    return filled


def ollama_generate(model: str, prompt: str, num_predict: int) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.1,
            "top_p": 0.9,
            "num_predict": num_predict,
        },
    }
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.load(response)
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Ollama is not reachable at {API_URL}: {exc}") from exc
    text = data.get("response", "").strip()
    if not text:
        raise RuntimeError(f"{model} returned an empty response; thinking chars: {len(data.get('thinking', ''))}")
    return text


def safe_name(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", model).strip("-").lower()


def run_scenario(model: str, scenario: str, force: bool) -> dict[str, str]:
    template = (ROOT / "meta-prompt.txt").read_text(encoding="utf-8")
    input_path = ROOT / "inputs" / f"{scenario}-input.txt"
    weak_path = ROOT / "inputs" / f"weak-prompt-{scenario}.txt"
    values = parse_input(input_path)
    filled = fill_meta_prompt(template, values)

    model_slug = safe_name(model)
    import sys as _sys

    from evidence_output import resolve_subdir

    # canonical experiment outputs live in outputs/; reproduction runs write to runs/<timestamp>/outputs
    outputs = resolve_subdir("outputs", "--write-canonical" in _sys.argv)
    outputs.mkdir(parents=True, exist_ok=True)
    filled_path = outputs / f"filled-meta-prompt-{scenario}.txt"
    generated_prompt_path = outputs / f"generated-prompt-{model_slug}-{scenario}.txt"
    strong_output_path = outputs / f"strong-output-{model_slug}-{scenario}.md"
    weak_output_path = outputs / f"weak-output-{model_slug}-{scenario}.md"

    filled_path.write_text(filled + "\n", encoding="utf-8", newline="\n")

    if force or not generated_prompt_path.exists():
        generated_prompt = ollama_generate(model, filled, num_predict=1400)
        generated_prompt_path.write_text(generated_prompt + "\n", encoding="utf-8", newline="\n")
    else:
        generated_prompt = generated_prompt_path.read_text(encoding="utf-8")

    if force or not strong_output_path.exists():
        strong_output = ollama_generate(model, generated_prompt, num_predict=2200)
        strong_output_path.write_text(strong_output + "\n", encoding="utf-8", newline="\n")

    if force or not weak_output_path.exists():
        weak_output = ollama_generate(model, weak_path.read_text(encoding="utf-8"), num_predict=1600)
        weak_output_path.write_text(weak_output + "\n", encoding="utf-8", newline="\n")

    return {
        "scenario": scenario,
        "model": model,
        "filled_meta_prompt": filled_path.name,
        "generated_prompt": generated_prompt_path.name,
        "strong_output": strong_output_path.name,
        "weak_output": weak_output_path.name,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Qwen3.5:9b")
    parser.add_argument("--scenario", choices=["llm-streaming", "registration", "all"], default="all")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    scenarios = ["llm-streaming", "registration"] if args.scenario == "all" else [args.scenario]
    started = time.time()
    results = [run_scenario(args.model, scenario, args.force) for scenario in scenarios]
    manifest = {
        "methodology": {
            "date": "2026-12-18",
            "runner": "Ollama local HTTP API",
            "temperature": 0.1,
            "top_p": 0.9,
            "think": False,
        },
        "results": results,
    }
    from evidence_output import CANONICAL as _CANONICAL
    from evidence_output import compare_json_leaves, resolve_subdir

    write_canonical = "--write-canonical" in sys.argv
    manifest_dir = resolve_subdir("outputs", write_canonical)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / f"experiment-manifest-{safe_name(args.model)}.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    if not write_canonical:
        print()
        print(f"reproduction written under {manifest_dir.relative_to(ROOT)} — canonical evidence untouched")
        print("comparison vs canonical evidence:")
        canonical_manifest = _CANONICAL.parent / "outputs" / manifest_path.name
        if canonical_manifest.exists():
            compare_json_leaves(manifest_path, canonical_manifest, manifest_path.name)
        else:
            print(f"  {manifest_path.name}: no canonical counterpart")
    else:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
    print(json.dumps({"elapsed_seconds": round(time.time() - started, 2), "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
