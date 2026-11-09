#!/usr/bin/env python3
"""Report a flat, deterministic queue of local human-review items."""
from __future__ import annotations

import argparse
import json
import sys
from json import JSONDecodeError
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from education_adaptation_cards import load_json, validate_doc

REPORT_TYPE = "education_adaptation_cards.reviewer_action_queue"
REPORT_VERSION = "1.0"
BOUNDARY_STATEMENT = (
    "This is a local human-review convenience surface only; items are not scoring, grading, diagnosis, profiling, "
    "readiness, approval, or deployment authority."
)
REVIEW_STATUSES = {"draft_only", "needs_human_review"}
QUESTION_STATUSES = {"unanswered", "partially_sourced", "out_of_scope"}
MISCONCEPTION_SEVERITIES = {"high", "unknown"}
ASSESSMENT_GATE_STATUSES = {"fail", "needs_review", "not_run"}


def display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return resolved.name or "."


def string_list(value: Any) -> list[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def item(kind: str, identifier: str, reason: str, location: str, action: str, **extra: Any) -> dict[str, Any]:
    result = {
        "kind": kind,
        "id": identifier,
        "reason": reason,
        "location": location,
        "action": action,
    }
    result.update(extra)
    return result


def reviewer_action_queue(doc: dict[str, Any], source_path: Path) -> dict[str, Any]:
    packet = doc["review_packet"]
    items: list[dict[str, Any]] = []

    packet_status = packet["packet_status"]
    if packet_status in REVIEW_STATUSES:
        items.append(item(
            "packet_review",
            f"packet:{packet['packet_id']}",
            packet_status,
            "review_packet.packet_status",
            "Have a human reviewer inspect the packet's local review state.",
        ))

    dossier = doc.get("learning_dossier")
    if isinstance(dossier, dict):
        mission = dossier.get("learning_mission", {})
        if isinstance(mission, dict) and mission.get("review_state") in REVIEW_STATUSES:
            items.append(item(
                "dossier_review_state",
                f"dossier:{mission['mission_id']}",
                mission["review_state"],
                "learning_dossier.learning_mission.review_state",
                "Have a human reviewer inspect the dossier mission's local review state.",
            ))
        gate = dossier.get("review_gate")
        if isinstance(gate, dict) and gate.get("status") in REVIEW_STATUSES:
            items.append(item(
                "dossier_review_gate",
                f"dossier_gate:{gate['gate_id']}",
                gate["status"],
                "learning_dossier.review_gate.status",
                "Have a human reviewer inspect the dossier review gate and its required evidence.",
                evidence_required_ids=string_list(gate.get("evidence_required_ids")),
            ))

    for card_index, card in enumerate(doc.get("education_adaptation_cards", [])):
        if not isinstance(card, dict):
            continue
        card_id = card["card_id"]
        review = card.get("human_review")
        if isinstance(review, dict) and review.get("status") in REVIEW_STATUSES:
            items.append(item(
                "card_review",
                f"card:{card_id}",
                review["status"],
                f"education_adaptation_cards[{card_index}].human_review.status",
                "Have a human reviewer inspect this card's local review state.",
            ))

        for question_index, question in enumerate(card.get("learner_questions", [])):
            if not isinstance(question, dict) or question.get("question_status") not in QUESTION_STATUSES:
                continue
            items.append(item(
                "learner_question",
                f"question:{card_id}:{question['question_id']}",
                question["question_status"],
                f"card:{card_id}.learner_questions[{question_index}]",
                "Have a human reviewer inspect this learner question and its source binding.",
                source_ids=string_list(question.get("source_ids")),
            ))

        for evidence_index, evidence in enumerate(card.get("misconception_evidence", [])):
            if not isinstance(evidence, dict) or evidence.get("severity") not in MISCONCEPTION_SEVERITIES:
                continue
            items.append(item(
                "misconception_evidence",
                f"misconception:{card_id}:{evidence['misconception_id']}",
                evidence["severity"],
                f"card:{card_id}.misconception_evidence[{evidence_index}]",
                "Have a human reviewer inspect this misconception evidence and its source binding.",
                source_ids=string_list(evidence.get("source_ids")),
            ))

        for gate_index, assessment_gate in enumerate(card.get("assessment_gates", [])):
            if not isinstance(assessment_gate, dict) or assessment_gate.get("gate_status") not in ASSESSMENT_GATE_STATUSES:
                continue
            items.append(item(
                "assessment_gate",
                f"gate:{card_id}:{assessment_gate['gate_id']}",
                assessment_gate["gate_status"],
                f"education_adaptation_cards[{card_index}].assessment_gates[{gate_index}].gate_status",
                "Have a human reviewer inspect this assessment gate and its required evidence.",
                evidence_required=string_list(assessment_gate.get("evidence_required")),
            ))

    by_kind: dict[str, int] = {}
    by_reason: dict[str, int] = {}
    for queue_item in items:
        by_kind[queue_item["kind"]] = by_kind.get(queue_item["kind"], 0) + 1
        by_reason[queue_item["reason"]] = by_reason.get(queue_item["reason"], 0) + 1

    return {
        "report_type": REPORT_TYPE,
        "report_version": REPORT_VERSION,
        "source_path": display_path(source_path),
        "packet_id": packet["packet_id"],
        "boundary_statement": BOUNDARY_STATEMENT,
        "items": items,
        "counts": {"total": len(items), "by_kind": by_kind, "by_reason": by_reason},
    }


def render_json(report: dict[str, Any]) -> bytes:
    return (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def render_human(report: dict[str, Any]) -> str:
    lines = [
        "reviewer_action_queue",
        f"source={report['source_path']}",
        f"packet_id={report['packet_id']}",
        f"boundary={report['boundary_statement']}",
    ]
    for queue_item in report["items"]:
        lines.append(
            f"- {queue_item['kind']} id={queue_item['id']} reason={queue_item['reason']} "
            f"location={queue_item['location']} action={queue_item['action']}"
        )
    lines.append(f"counts={json.dumps(report['counts'], ensure_ascii=False, sort_keys=True)}")
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to an education adaptation card JSON fixture")
    parser.add_argument("--format", choices=["human", "json"], default="human", help="Output format")
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("--output", type=Path, help="Write output to a file instead of stdout")
    output_group.add_argument("--check", type=Path, help="Compare deterministic JSON to a checked-in report without writing files")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source_path = args.input.resolve()
    try:
        doc = load_json(source_path)
    except OSError:
        print(f"reviewer_action_queue_report=failed input={display_path(args.input)} error=unreadable_input", file=sys.stderr)
        return 1
    except JSONDecodeError:
        print(f"reviewer_action_queue_report=failed input={display_path(args.input)} error=invalid_json", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"reviewer_action_queue_report=failed input={display_path(args.input)} error=invalid_utf8", file=sys.stderr)
        return 1
    if not isinstance(doc, dict):
        print(f"reviewer_action_queue_report=failed input={display_path(args.input)} error=top_level_not_object", file=sys.stderr)
        return 1
    try:
        validate_doc(doc, source_path.name)
    except (AssertionError, KeyError, TypeError, ValueError):
        print(f"reviewer_action_queue_report=failed input={display_path(args.input)} error=validation_failed", file=sys.stderr)
        return 1

    report = reviewer_action_queue(doc, source_path)
    rendered_json = render_json(report)
    if args.check:
        try:
            checked_in = args.check.read_bytes()
        except OSError:
            print(f"reviewer_action_queue_check=failed target={display_path(args.check)} error=unreadable_target", file=sys.stderr)
            return 1
        if checked_in != rendered_json:
            print(f"reviewer_action_queue_check=stale target={display_path(args.check)}", file=sys.stderr)
            return 1
        print(f"reviewer_action_queue_check=ok target={display_path(args.check)}")
        return 0

    rendered = rendered_json if args.format == "json" else render_human(report).encode("utf-8")
    if args.output:
        try:
            args.output.write_bytes(rendered)
        except OSError:
            print(f"reviewer_action_queue_report=failed target={display_path(args.output)} error=unwritable_output", file=sys.stderr)
            return 1
    else:
        sys.stdout.buffer.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
