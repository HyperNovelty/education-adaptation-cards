#!/usr/bin/env python3
"""Render the deterministic reviewer action queue as self-contained offline HTML."""
from __future__ import annotations

import argparse
from html import escape
import os
import re
import sys
import tempfile
from json import JSONDecodeError
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from education_adaptation_cards import load_json, validate_doc
from scripts.report_reviewer_action_queue import reviewer_action_queue


ABSOLUTE_PATH_SIGNAL = re.compile(
    r"(?:"
    r"file://"
    r"|(?<!\w)(?<!/)(?<!://)/(?!/)(?=[^\s()])"
    r"|(?<!\w)(?<!:)//(?=[^\s()])"
    r"|(?<!\w)[A-Za-z]:[\\/](?=[^\s()])"
    r"|(?<!\w)\\\\(?=[^\s()])"
    r")",
    re.IGNORECASE,
)
PATH_REDACTION = "[absolute path redacted]"


def display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return resolved.name or "."


def h(value: Any) -> str:
    """Escape fixture-derived values for both text and attributes."""
    raw = str(value)
    sanitized = PATH_REDACTION if ABSOLUTE_PATH_SIGNAL.search(raw) else raw
    return escape(sanitized, quote=True)


def value_list(values: Any) -> str:
    if not isinstance(values, list) or not values:
        return "none"
    return ", ".join(h(value) for value in values)


def field(label: str, value: Any) -> str:
    return f'<div class="field"><dt>{h(label)}</dt><dd>{h(value)}</dd></div>'


def list_field(label: str, values: Any) -> str:
    return f'<div class="field"><dt>{h(label)}</dt><dd>{value_list(values)}</dd></div>'


def render_html(report: dict[str, Any]) -> str:
    counts = report["counts"]
    summary = (
        field("Total pending items", counts["total"])
        + field("Counts by kind", ", ".join(f"{h(key)}: {h(value)}" for key, value in counts["by_kind"].items()))
        + field("Counts by reason", ", ".join(f"{h(key)}: {h(value)}" for key, value in counts["by_reason"].items()))
    )
    items: list[str] = []
    for index, queue_item in enumerate(report["items"], start=1):
        bindings = ""
        if "source_ids" in queue_item:
            bindings += list_field("Source IDs", queue_item["source_ids"])
        if "evidence_required_ids" in queue_item:
            bindings += list_field("Evidence required IDs", queue_item["evidence_required_ids"])
        if "evidence_required" in queue_item:
            bindings += list_field("Evidence required", queue_item["evidence_required"])
        items.append(
            '<article class="queue-item">'
            f"<h3>Item {index}: <span class=\"id\">{h(queue_item['id'])}</span></h3>"
            f"<dl>{field('Kind', queue_item['kind'])}{field('Reason', queue_item['reason'])}"
            f"{field('Location', queue_item['location'])}{field('Action', queue_item['action'])}{bindings}</dl>"
            "</article>"
        )
    if not items:
        items.append("<p>No pending local-review items.</p>")
    css = """*{box-sizing:border-box}body{margin:0;background:#f4f1ea;color:#20252a;font:16px/1.55 Georgia,serif}main{max-width:1100px;margin:0 auto;padding:2rem 1.25rem 4rem}header,section,article{background:#fffdf8;border:1px solid #d8d1c4;border-radius:8px;padding:1.25rem;margin:0 0 1rem;box-shadow:0 2px 8px #20252a12}header{border-top:8px solid #315c58}.eyebrow,.id{font:600 .78rem/1.3 Consolas,monospace;letter-spacing:.04em}.eyebrow{color:#315c58}.boundary{background:#fff1c9;border-left:4px solid #b77718;padding:.75rem}h1,h2,h3{font-family:Arial,sans-serif;line-height:1.2}h1{font-size:2.1rem}h2{color:#315c58;border-bottom:1px solid #ded7ca;padding-bottom:.4rem}.field{display:grid;grid-template-columns:minmax(10rem,25%) 1fr;gap:.75rem;border-bottom:1px solid #eee8dc;padding:.35rem 0}.field:last-child{border-bottom:0}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}.id{color:#694f2e}.queue-item{background:#fffefa;box-shadow:none;border-left:4px solid #739b82}p{margin:.6rem 0}@media print{body{background:white}main{max-width:none;padding:.25in}section,article,header{break-inside:avoid;box-shadow:none}}"""
    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>Reviewer action queue: {h(report['packet_id'])}</title>\n<style>{css}</style>\n"
        "</head>\n<body><main>"
        f"<header><p class=\"eyebrow\">OFFLINE REVIEWER ACTION QUEUE</p><h1>Reviewer action queue</h1>"
        f"<p class=\"boundary\">{h(report['boundary_statement'])}</p></header>"
        f"<section><h2>Queue metadata</h2><dl>{field('Source fixture', report['source_path'])}"
        f"{field('Packet ID', report['packet_id'])}{field('Report version', report['report_version'])}</dl></section>"
        f"<section><h2>Counts</h2><dl>{summary}</dl></section>"
        f"<section><h2>Pending items, in source order</h2>{''.join(items)}</section>"
        "</main></body>\n</html>\n"
    )


def failure(error: str, path: Path, detail: str | None = None) -> None:
    suffix = f" detail={detail}" if detail else ""
    print(f"reviewer_action_queue_html=failed input={display_path(path)} error={error}{suffix}", file=sys.stderr)


def load_report(source_path: Path) -> dict[str, Any] | None:
    try:
        doc = load_json(source_path)
    except FileNotFoundError:
        failure("unreadable_input", source_path)
        return None
    except OSError:
        failure("unreadable_input", source_path)
        return None
    except JSONDecodeError:
        failure("malformed_json", source_path)
        return None
    except UnicodeDecodeError:
        failure("invalid_utf8", source_path)
        return None
    if not isinstance(doc, dict):
        failure("top_level_not_object", source_path)
        return None
    try:
        validate_doc(doc, source_path.name)
    except (AssertionError, KeyError, TypeError, ValueError):
        failure("validation_failed", source_path)
        return None
    return reviewer_action_queue(doc, source_path)


def write_output_atomically(path: Path, content: bytes) -> None:
    path = path.resolve()
    temporary_path: Path | None = None
    try:
        descriptor, temporary_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
        temporary_path = Path(temporary_name)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
            handle.flush()
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("--output", type=Path)
    output_group.add_argument("--check", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source_path = args.input.resolve()
    report = load_report(source_path)
    if report is None:
        return 1
    rendered = render_html(report).encode("utf-8")
    if args.check:
        try:
            checked_in = args.check.read_bytes()
        except OSError:
            print(f"reviewer_action_queue_html_check=failed target={display_path(args.check)} error=unreadable_target", file=sys.stderr)
            return 1
        if checked_in != rendered:
            print(f"reviewer_action_queue_html_check=stale target={display_path(args.check)}", file=sys.stderr)
            return 1
        print(f"reviewer_action_queue_html_check=ok target={display_path(args.check)}")
        return 0
    if args.output:
        try:
            write_output_atomically(args.output, rendered)
        except OSError:
            print(f"reviewer_action_queue_html=failed target={display_path(args.output)} error=unwritable_output", file=sys.stderr)
            return 1
        return 0
    sys.stdout.buffer.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
