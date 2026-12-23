#!/usr/bin/env python3
"""Run the Prompt Engineer evals against any OpenAI-compatible chat API.

Standard library only. Parses tests/evals.md (the single source of truth),
sends each input with SKILL.md as the system prompt, then asks a grader model
to check every "Must" item. Saves raw responses and a summary under
tests/results/<timestamp>/.

Environment:
    EVAL_API_KEY       API key (required unless --dry-run)
    EVAL_MODEL         Chat model to evaluate (required unless --dry-run)
    EVAL_API_BASE      Base URL, default https://api.openai.com/v1
    EVAL_GRADER_MODEL  Model used for grading, defaults to EVAL_MODEL
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


HERE = Path(__file__).resolve().parent
DEFAULT_EVALS = HERE / "evals.md"
DEFAULT_SKILL = HERE.parent / "SKILL.md"

USER_AGENT = "Mozilla/5.0 (compatible; prompt-engineer-evals/0.3.0; +https://github.com)"
MAX_RETRIES = 6

SECTION_RE = re.compile(r"^## (E\d+)\s*-\s*(.+)$")
INPUT_RE = re.compile(r"^\*\*Input:\*\*\s*`(.*)`\s*$")
MUST_RE = re.compile(r"^- \[ \] (.+)$")

GRADER_SYSTEM = """You are grading whether an AI assistant followed a skill.
You will receive the user's input, the assistant's response, and a numbered list of requirements ("must" items).
For each requirement decide pass (true) or fail (false) based ONLY on the assistant's response.
Be strict but fair: a requirement passes only if the response clearly satisfies it.
Judge each requirement independently; one failure must not influence another.
Your pass flag must match your reason: if your reason says the requirement is satisfied, pass must be true; if it says the requirement is not satisfied, pass must be false.
Return exactly one object per requirement, using the requirement's number as "index" (no extra objects, no omissions).
Return ONLY a JSON array, in order:
[{"index": 1, "pass": true, "reason": "short reason"}]
No prose, no code fences."""


def parse_evals(path: Path) -> list[dict]:
    evals: list[dict] = []
    current: dict | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        match = SECTION_RE.match(line)
        if match:
            current = {"id": match.group(1), "title": match.group(2).strip(), "input": None, "must": []}
            evals.append(current)
            continue
        if current is None:
            continue
        match = INPUT_RE.match(line)
        if match:
            current["input"] = match.group(1)
            continue
        match = MUST_RE.match(line)
        if match:
            current["must"].append(match.group(1).strip())
    return [e for e in evals if e["input"] is not None and e["must"]]


def retry_delay(body: str, attempt: int) -> float:
    match = re.search(r"try again in ([0-9.]+)s", body)
    if match:
        return min(float(match.group(1)) + 1.0, 120.0)
    return min(20.0 * (2**attempt), 120.0)


def chat(base: str, key: str, model: str, messages: list[dict], temperature: float = 0.2) -> str:
    payload = json.dumps({"model": model, "messages": messages, "temperature": temperature}).encode()
    request = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    for attempt in range(MAX_RETRIES):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", "replace")[:2000]
            if err.code == 429 and attempt < MAX_RETRIES - 1:
                wait = retry_delay(body, attempt)
                print(f"  rate limited; retrying in {wait:.0f}s (attempt {attempt + 1}/{MAX_RETRIES})")
                time.sleep(wait)
                continue
            raise RuntimeError(f"API error {err.code}: {body}") from err
    raise RuntimeError("unreachable")


ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def clean_cli_output(text: str) -> str:
    text = ANSI_RE.sub("", text)
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip():
            if re.match(r"^> [\w.-]+ · .+$", line.strip()):
                lines.pop(index)
            break
    return "\n".join(lines).strip()


def chat_via_cli(model: str, messages: list[dict]) -> str:
    merged = "\n\n".join(f"## {message['role'].upper()}\n\n{message['content']}" for message in messages)
    handle = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
    try:
        handle.write(merged)
        handle.close()
        command = (
            f'opencode run --model {model} --archived --file "{handle.name}" '
            '"Follow the attached instructions and produce the required response. Do not use any tools."'
        )
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
    finally:
        Path(handle.name).unlink(missing_ok=True)
    if result.returncode != 0:
        raise RuntimeError(f"opencode run failed ({result.returncode}): {(result.stderr or result.stdout)[:1000]}")
    return clean_cli_output(result.stdout)


def parse_grade(text: str, count: int) -> list[dict | None] | None:
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1 or end < start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, list):
        return None
    by_index: dict[int, dict] = {}
    for position, entry in enumerate(data, 1):
        if not isinstance(entry, dict):
            continue
        index = entry.get("index")
        if not isinstance(index, int) or not 1 <= index <= count:
            index = position
        if 1 <= index <= count and index not in by_index:
            by_index[index] = entry
    return [by_index.get(index) for index in range(1, count + 1)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="print what would run; no network calls")
    parser.add_argument("--only", default="", help="comma-separated eval IDs, e.g. E1,E4")
    parser.add_argument("--evals", type=Path, default=DEFAULT_EVALS)
    parser.add_argument("--skill", type=Path, default=DEFAULT_SKILL)
    parser.add_argument("--out", type=Path, default=None, help="output directory (default: tests/results/<timestamp>)")
    parser.add_argument(
        "--via-opencode",
        action="store_true",
        help="call models through the local `opencode run` CLI instead of an HTTP API (no API key needed)",
    )
    parser.add_argument("--model", default="", help="provider/model override (e.g. opencode/deepseek-v4.1-flash-free)")
    parser.add_argument("--grader", default="", help="grader provider/model override (defaults to --model)")
    args = parser.parse_args()

    base = os.environ.get("EVAL_API_BASE") or "https://api.openai.com/v1"
    key = os.environ.get("EVAL_API_KEY") or ""
    model = args.model or os.environ.get("EVAL_MODEL") or ""
    grader = args.grader or os.environ.get("EVAL_GRADER_MODEL") or model

    def call(messages: list[dict], target: str, temperature: float = 0.2) -> str:
        if args.via_opencode:
            return chat_via_cli(target, messages)
        return chat(base, key, target, messages, temperature)

    evals = parse_evals(args.evals)
    wanted = {item.strip().upper() for item in args.only.split(",") if item.strip()}
    if wanted:
        evals = [e for e in evals if e["id"] in wanted]
        missing = wanted - {e["id"] for e in evals}
        if missing:
            print(f"warning: no such eval(s): {', '.join(sorted(missing))}", file=sys.stderr)
    if not evals:
        print("No evals matched.", file=sys.stderr)
        return 2

    if args.dry_run:
        print(f"Skill: {args.skill}")
        print(f"Evals: {args.evals} ({len(evals)} selected)")
        if args.via_opencode:
            print("Mode:  opencode run CLI")
        else:
            print(f"API:   {base}/chat/completions")
        print(f"Model: {model or '<EVAL_MODEL>'}; grader: {grader or '<EVAL_MODEL>'}")
        for item in evals:
            print(f"\n## {item['id']} - {item['title']}\nInput: {item['input']}")
            for index, must in enumerate(item["must"], 1):
                print(f"  {index}. {must}")
        return 0

    if args.via_opencode:
        if not model:
            print("EVAL_MODEL (or --model) is required with --via-opencode.", file=sys.stderr)
            return 2
    elif not key or not model:
        print("EVAL_API_KEY and EVAL_MODEL are required (or use --dry-run).", file=sys.stderr)
        return 2
    if not args.skill.is_file():
        print(f"Skill file not found: {args.skill}", file=sys.stderr)
        return 2

    skill = args.skill.read_text(encoding="utf-8")
    out_dir = args.out or (HERE / "results" / datetime.now().strftime("%Y%m%d-%H%M%S"))
    out_dir.mkdir(parents=True, exist_ok=True)

    summary: list[tuple[str, str, int, int]] = []
    for item in evals:
        print(f"\n=== {item['id']} - {item['title']} ===")
        try:
            response = call(
                [
                    {"role": "system", "content": skill},
                    {"role": "user", "content": item["input"]},
                ],
                model,
            )
        except Exception as err:
            print(f"  ERROR: {err}")
            summary.append((item["id"], "ERROR", 0, len(item["must"])))
            continue

        (out_dir / f"{item['id']}.md").write_text(
            f"# {item['id']} - {item['title']}\n\n## Input\n\n```text\n{item['input']}\n```\n\n"
            f"## Response\n\n{response}\n\n## Must items\n\n"
            + "".join(f"- [ ] {must}\n" for must in item["must"]),
            encoding="utf-8",
        )

        must_block = "\n".join(f"{index}. {must}" for index, must in enumerate(item["must"], 1))
        grade_text = (
            f"## User input\n\n{item['input']}\n\n## Assistant response\n\n{response}\n\n"
            f"## Requirements\n\n{must_block}"
        )
        grades: list[dict | None] | None = None
        raw = ""
        for _attempt in range(2):
            try:
                raw = call(
                    [
                        {"role": "system", "content": GRADER_SYSTEM},
                        {"role": "user", "content": grade_text},
                    ],
                    grader,
                    temperature=0,
                )
            except Exception as err:
                print(f"  grader ERROR: {err}")
                raw = ""
                break
            grades = parse_grade(raw, len(item["must"]))
            if grades and all(grade is not None for grade in grades):
                break

        if not raw:
            summary.append((item["id"], "UNGRADED", 0, len(item["must"])))
            continue
        if grades is None:
            (out_dir / f"{item['id']}.grader-raw.txt").write_text(raw, encoding="utf-8")
            print("  grader returned unparseable output (saved raw)")
            summary.append((item["id"], "UNGRADED", 0, len(item["must"])))
            continue

        passed = 0
        ungraded = 0
        for index, (must, grade) in enumerate(zip(item["must"], grades), 1):
            if grade is None:
                ungraded += 1
                print(f"  [????] {index}. {must} - not graded")
                continue
            ok = bool(grade.get("pass"))
            passed += ok
            reason = (grade.get("reason") or "").strip()
            print(f"  [{'PASS' if ok else 'FAIL'}] {index}. {must}" + (f" - {reason}" if reason else ""))
        if ungraded:
            status = "UNGRADED"
        else:
            status = "PASS" if passed == len(item["must"]) else "FAIL"
        summary.append((item["id"], status, passed, len(item["must"])))
        time.sleep(0.5)

    print("\n=== Summary ===")
    for eval_id, status, passed, total in summary:
        print(f"{eval_id:>4}  {status:<8} {passed}/{total}")
    print(f"\nSaved to {out_dir}")

    return 0 if all(status == "PASS" for _, status, _, _ in summary) else 1


if __name__ == "__main__":
    sys.exit(main())
