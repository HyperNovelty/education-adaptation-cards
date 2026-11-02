#!/usr/bin/env python3
"""Report assessment-gate statuses and evidence requirements for local review."""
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

REPORT_TYPE = "education_adaptation_cards.assessment_gate_status"
REPORT_VERSION = "1.0"
BOUNDARY_STATEMENT = (
    "This is a local reviewer decision surface only; attention items require human inspection and are not "
    "scores, grades, diagnoses, profiles, readiness claims, approvals, or deployment authorization."
)
ATTENTION_STATUSES = {"fail", "needs_review", "not_run"}
HUMAN_REVIEW_ATTENTION_STATUSES = {"draft_only", "needs_human_review"}


def display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return path.name


def string_list(value: Any) -> list[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def assessment_gate_status_report(doc: dict[str, Any], source_path: Path) -> dict[str, Any]:
    packet = doc.get("review_packet", {})
    report: dict[str, Any] = {
        "report_type": REPORT_TYPE,
        "report_version": REPORT_VERSION,
        "source_path": display_path(source_path),
        "packet_id": packet.get("packet_id") if isinstance(packet, dict) else None,
        "boundary_statement": BOUNDARY_STATEMENT,
        "assessment_cards": [],
        "dossier_review_gate": None,
        "attention_items": [],
        "counts": {},
    }

    for card_index, card in enumerate(doc.get("education_adaptation_cards", [])):
        if not isinstance(card, dict) or card.get("card_type") != "assessment_gate_card":
            continue
        card_id = card.get("card_id")
        review = card.get("human_review", {})
        review_status = review.get("status") if isinstance(review, dict) else None
        card_report = {
            "card_id": card_id,
            "card_type": card.get("card_type"),
            "human_review": {
                "status": review_status,
                "required_roles": string_list(review.get("required_roles")) if isinstance(review, dict) else [],
            },
            "assessment_gates": [],
        }
        if review_status in HUMAN_REVIEW_ATTENTION_STATUSES:
            report["attention_items"].append({
                "kind": "assessment_card_human_review",
                "id": card_id,
                "reason": review_status,
                "location": f"education_adaptation_cards[{card_index}].human_review.status",
            })
        for gate_index, gate in enumerate(card.get("assessment_gates", [])):
            if not isinstance(gate, dict):
                continue
            gate_status = gate.get("gate_status")
            card_report["assessment_gates"].append({
                "gate_id": gate.get("gate_id"),
                "gate_name": gate.get("gate_name"),
                "gate_status": gate_status,
                "evidence_required": string_list(gate.get("evidence_required")),
            })
            if gate_status in ATTENTION_STATUSES:
                report["attention_items"].append({
                    "kind": "assessment_gate",
                    "id": gate.get("gate_id"),
                    "reason": gate_status,
                    "location": f"education_adaptation_cards[{card_index}].assessment_gates[{gate_index}].gate_status",
                })
        report["assessment_cards"].append(card_report)

    dossier = doc.get("learning_dossier")
    gate = dossier.get("review_gate") if isinstance(dossier, dict) else None
    if isinstance(gate, dict):
        status = gate.get("status")
        report["dossier_review_gate"] = {
            "gate_id": gate.get("gate_id"),
            "status": status,
            "required_roles": string_list(gate.get("required_roles")),
            "evidence_required_ids": string_list(gate.get("evidence_required_ids")),
            "reviewer_note": gate.get("reviewer_note"),
        }
        if status in HUMAN_REVIEW_ATTENTION_STATUSES:
            report["attention_items"].append({
                "kind": "dossier_review_gate",
                "id": gate.get("gate_id"),
                "reason": status,
                "location": "learning_dossier.review_gate.status",
            })

    gates = [gate for card in report["assessment_cards"] for gate in card["assessment_gates"]]
    card_reviews = [card["human_review"] for card in report["assessment_cards"]]
    report["counts"] = {
        "assessment_cards": len(report["assessment_cards"]),
        "assessment_gates": len(gates),
        "dossier_review_gates": 1 if report["dossier_review_gate"] else 0,
        "attention_items": len(report["attention_items"]),
        "assessment_gates_by_status": {
            status: sum(1 for gate in gates if gate["gate_status"] == status)
            for status in ("pass", "fail", "needs_review", "not_run")
        },
        "card_human_review_by_status": {
            status: sum(1 for review in card_reviews if review["status"] == status)
            for status in ("draft_only", "needs_human_review")
        },
        "dossier_review_gate_by_status": {
            status: int(report["dossier_review_gate"] is not None and report["dossier_review_gate"]["status"] == status)
            for status in ("draft_only", "needs_human_review")
        },
    }
    return report


def render_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"


def render_human(report: dict[str, Any]) -> str:
    lines = [
        "assessment_gate_status_report",
        f"source={report['source_path']}",
        f"packet_id={report['packet_id']}",
        f"boundary={report['boundary_statement']}",
    ]
    for card in report["assessment_cards"]:
        review = card["human_review"]
        lines.append(f"- card {card['card_id']} type={card['card_type']} human_review={review['status']} roles={','.join(review['required_roles'])}")
        for gate in card["assessment_gates"]:
            lines.append(f"  - gate {gate['gate_id']} status={gate['gate_status']} evidence={'; '.join(gate['evidence_required'])}")
    if report["dossier_review_gate"]:
        gate = report["dossier_review_gate"]
        lines.append(f"- dossier_review_gate {gate['gate_id']} status={gate['status']} roles={','.join(gate['required_roles'])} evidence_ids={','.join(gate['evidence_required_ids'])}")
    for item in report["attention_items"]:
        lines.append(f"attention kind={item['kind']} id={item['id']} reason={item['reason']} location={item['location']}")
    lines.append(f"counts={json.dumps(report['counts'], sort_keys=True)}")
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
    except (OSError, JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"assessment_gate_status_report=failed input={source_path} error={exc}", file=sys.stderr)
        return 1
    if not isinstance(doc, dict):
        print(f"assessment_gate_status_report=failed input={source_path} error=top-level JSON must be object", file=sys.stderr)
        return 1
    try:
        validate_doc(doc, source_path.name)
    except AssertionError as exc:
        print(f"assessment_gate_status_report=failed input={source_path} validation_error={exc}", file=sys.stderr)
        return 1

    rendered_json = render_json(assessment_gate_status_report(doc, source_path))
    if args.check:
        try:
            checked_in = args.check.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"assessment_gate_status_check=failed target={args.check} error={exc}", file=sys.stderr)
            return 1
        if checked_in != rendered_json:
            print(f"assessment_gate_status_check=stale target={args.check}", file=sys.stderr)
            return 1
        print(f"assessment_gate_status_check=ok target={args.check}")
        return 0

    rendered = rendered_json if args.format == "json" else render_human(json.loads(rendered_json))
    if args.output:
        try:
            args.output.write_text(rendered, encoding="utf-8")
        except OSError as exc:
            print(f"assessment_gate_status_report=failed target={args.output} error={exc}", file=sys.stderr)
            return 1
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
