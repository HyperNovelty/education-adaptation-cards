from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from education_adaptation_cards import load_json, validate_doc

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/report_reviewer_action_queue.py"
FIXTURES = [
    ROOT / "examples/education_cards.minimal.json",
    ROOT / "examples/education_cards.review_packet_fixture.json",
    ROOT / "examples/education_cards.public_domain_folder_dossier.json",
]
REPORTS = [
    ROOT / "examples/rendered/minimal_reviewer_action_queue.json",
    ROOT / "examples/rendered/review_packet_reviewer_action_queue.json",
    ROOT / "examples/rendered/public_domain_reviewer_action_queue.json",
]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=ROOT, text=True, capture_output=True, check=False)


class ReviewerActionQueueTests(unittest.TestCase):
    EXPECTED_QUEUE_TUPLES = {
        "education_cards.minimal.json": [
            ("packet_review", "packet:synthetic_review_packet_minimal", "draft_only", "review_packet.packet_status"),
            ("card_review", "card:teacher_card_minimal", "needs_human_review", "education_adaptation_cards[0].human_review.status"),
            ("card_review", "card:student_card_minimal", "needs_human_review", "education_adaptation_cards[1].human_review.status"),
            ("learner_question", "question:student_card_minimal:question_source_confidence", "partially_sourced", "card:student_card_minimal.learner_questions[0]"),
            ("card_review", "card:assessment_gate_card_minimal", "needs_human_review", "education_adaptation_cards[2].human_review.status"),
            ("assessment_gate", "gate:assessment_gate_card_minimal:source_support_gate", "needs_review", "education_adaptation_cards[2].assessment_gates[0].gate_status"),
            ("assessment_gate", "gate:assessment_gate_card_minimal:classroom_safety_gate", "needs_review", "education_adaptation_cards[2].assessment_gates[1].gate_status"),
        ],
        "education_cards.review_packet_fixture.json": [
            ("packet_review", "packet:voice_to_source_synthetic_packet_edu_mock", "draft_only", "review_packet.packet_status"),
            ("card_review", "card:teacher_card_source_locked_lesson", "needs_human_review", "education_adaptation_cards[0].human_review.status"),
            ("card_review", "card:student_card_guided_source_check", "needs_human_review", "education_adaptation_cards[1].human_review.status"),
            ("learner_question", "question:student_card_guided_source_check:question_candidate_source", "partially_sourced", "card:student_card_guided_source_check.learner_questions[1]"),
            ("misconception_evidence", "misconception:student_card_guided_source_check:misconception_candidate_as_approved", "high", "card:student_card_guided_source_check.misconception_evidence[0]"),
            ("card_review", "card:assessment_gate_card_review_packet_release", "needs_human_review", "education_adaptation_cards[2].human_review.status"),
            ("assessment_gate", "gate:assessment_gate_card_review_packet_release:source_ids_preserved", "needs_review", "education_adaptation_cards[2].assessment_gates[1].gate_status"),
            ("assessment_gate", "gate:assessment_gate_card_review_packet_release:human_review_roles_assigned", "needs_review", "education_adaptation_cards[2].assessment_gates[2].gate_status"),
        ],
        "education_cards.public_domain_folder_dossier.json": [
            ("packet_review", "packet:alice_public_domain_folder_dossier", "draft_only", "review_packet.packet_status"),
            ("dossier_review_state", "dossier:mission_source_to_claim", "needs_human_review", "learning_dossier.learning_mission.review_state"),
            ("dossier_review_gate", "dossier_gate:gate_folder_evidence_review", "needs_human_review", "learning_dossier.review_gate.status"),
            ("card_review", "card:teacher_card_alice_source_folder", "needs_human_review", "education_adaptation_cards[0].human_review.status"),
            ("card_review", "card:student_card_alice_source_check", "needs_human_review", "education_adaptation_cards[1].human_review.status"),
            ("card_review", "card:assessment_gate_card_alice_folder", "needs_human_review", "education_adaptation_cards[2].human_review.status"),
            ("assessment_gate", "gate:assessment_gate_card_alice_folder:folder_evidence_linked", "needs_review", "education_adaptation_cards[2].assessment_gates[1].gate_status"),
        ],
    }

    def test_shape_order_counts_and_boundary(self) -> None:
        expected = {"minimal_reviewer_action_queue.json": ("synthetic_review_packet_minimal", 7),
                    "review_packet_reviewer_action_queue.json": ("voice_to_source_synthetic_packet_edu_mock", 8),
                    "public_domain_reviewer_action_queue.json": ("alice_public_domain_folder_dossier", 7)}
        for report_path in REPORTS:
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(list(report), ["report_type", "report_version", "source_path", "packet_id", "boundary_statement", "items", "counts"])
            packet_id, total = expected[report_path.name]
            self.assertEqual(report["report_type"], "education_adaptation_cards.reviewer_action_queue")
            self.assertEqual(report["report_version"], "1.0")
            self.assertEqual(report["packet_id"], packet_id)
            self.assertEqual(len(report["items"]), total)
            self.assertEqual(report["counts"]["total"], total)
            self.assertTrue(all(list(i)[:5] == ["kind", "id", "reason", "location", "action"] for i in report["items"]))
            for phrase in ("not scoring", "approval", "readiness", "deployment authority"):
                self.assertIn(phrase, report["boundary_statement"])

    def test_expected_source_order_and_bindings(self) -> None:
        report = json.loads(REPORTS[1].read_text(encoding="utf-8"))
        self.assertEqual([i["kind"] for i in report["items"]], ["packet_review", "card_review", "card_review", "learner_question", "misconception_evidence", "card_review", "assessment_gate", "assessment_gate"])
        self.assertEqual(report["items"][3]["source_ids"], ["C001"])
        self.assertEqual(report["items"][4]["source_ids"], ["C001"])
        self.assertEqual(report["counts"]["by_reason"]["needs_review"], 2)
        dossier_report = json.loads(REPORTS[2].read_text(encoding="utf-8"))
        dossier_gate = next(i for i in dossier_report["items"] if i["kind"] == "dossier_review_gate")
        self.assertEqual(dossier_gate["evidence_required_ids"], ["evidence_source_id_present", "evidence_boundary_label_present"])

    def test_source_fixtures_define_complete_queue_order_independently(self) -> None:
        for fixture in FIXTURES:
            result = run_cli("--input", str(fixture), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            actual = [(item["kind"], item["id"], item["reason"], item["location"]) for item in report["items"]]
            self.assertEqual(actual, self.EXPECTED_QUEUE_TUPLES[fixture.name])

    def test_determinism_human_output_and_repo_relative_paths(self) -> None:
        for fixture, report_path in zip(FIXTURES, REPORTS):
            first = run_cli("--input", str(fixture), "--format", "json")
            second = run_cli("--input", str(fixture), "--format", "json")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(first.stdout.encode(), report_path.read_bytes())
            human = run_cli("--input", str(fixture))
            self.assertEqual(human.returncode, 0, human.stderr)
            self.assertIn("reviewer_action_queue\n", human.stdout)
            self.assertNotIn("/home/", json.loads(first.stdout)["source_path"])

    def test_all_declared_trigger_values_have_validator_valid_queue_regressions(self) -> None:
        base = load_json(FIXTURES[2])
        variants = [
            ("unanswered", "question_alice_supported_claim", [], None, None, (
                "learner_question", "question:student_card_alice_source_check:question_alice_supported_claim",
                "unanswered", "card:student_card_alice_source_check.learner_questions[0]",
            )),
            ("out_of_scope", "question_alice_supported_claim", [], None, None, (
                "learner_question", "question:student_card_alice_source_check:question_alice_supported_claim",
                "out_of_scope", "card:student_card_alice_source_check.learner_questions[0]",
            )),
            (None, None, None, "unknown", None, (
                "misconception_evidence", "misconception:student_card_alice_source_check:misconception_inference_as_fact",
                "unknown", "card:student_card_alice_source_check.misconception_evidence[0]",
            )),
            (None, None, None, None, "fail", (
                "assessment_gate", "gate:assessment_gate_card_alice_folder:folder_evidence_linked",
                "fail", "education_adaptation_cards[2].assessment_gates[1].gate_status",
            )),
            (None, None, None, None, "not_run", (
                "assessment_gate", "gate:assessment_gate_card_alice_folder:folder_evidence_linked",
                "not_run", "education_adaptation_cards[2].assessment_gates[1].gate_status",
            )),
        ]
        for question_status, question_id, source_ids, severity, gate_status, expected in variants:
            doc = json.loads(json.dumps(base))
            student_card = doc["education_adaptation_cards"][1]
            assessment_card = doc["education_adaptation_cards"][2]
            if question_status:
                question = next(q for q in student_card["learner_questions"] if q["question_id"] == question_id)
                question["question_status"] = question_status
                question["source_ids"] = source_ids
            if severity:
                student_card["misconception_evidence"][0]["severity"] = severity
            if gate_status:
                assessment_card["assessment_gates"][1]["gate_status"] = gate_status
            validate_doc(doc, "synthetic_reviewer_action_queue.json")
            with tempfile.TemporaryDirectory() as temp_dir:
                fixture = Path(temp_dir) / "synthetic.json"
                fixture.write_text(json.dumps(doc), encoding="utf-8")
                result = run_cli("--input", str(fixture), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            actual = [(i["kind"], i["id"], i["reason"], i["location"]) for i in report["items"]]
            self.assertIn(expected, actual)

    def test_paths_and_errors_never_leak_absolute_directories(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            external_input = temp / "external.json"
            external_input.write_bytes(FIXTURES[0].read_bytes())
            output = temp / "output.json"
            result = run_cli("--input", str(external_input), "--output", str(output))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(temp_dir, result.stdout + result.stderr + output.read_text(encoding="utf-8"))
            self.assertNotIn("/home/", result.stdout + result.stderr + output.read_text(encoding="utf-8"))

            malformed = temp / "malformed.json"; malformed.write_text("{", encoding="utf-8")
            non_object = temp / "array.json"; non_object.write_text("[]", encoding="utf-8")
            invalid = temp / "invalid.json"; invalid.write_text('{"safety_mode":"wrong"}', encoding="utf-8")
            utf8 = temp / "invalid_utf8.json"; utf8.write_bytes(b'{"x":\xff}')
            target = temp / "target.json"; target.write_bytes(b"sentinel\n")
            for source in (malformed, non_object, invalid, utf8, temp / "missing.json"):
                result = run_cli("--input", str(source), "--check", str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("reviewer_action_queue_report=failed", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn(temp_dir, result.stdout + result.stderr)
                self.assertNotIn("/home/", result.stdout + result.stderr)
                self.assertEqual(target.read_bytes(), b"sentinel\n")
            stale = run_cli("--input", str(FIXTURES[0]), "--check", str(target))
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("reviewer_action_queue_check=stale", stale.stderr)
            self.assertNotIn(temp_dir, stale.stdout + stale.stderr)
            self.assertNotIn("/home/", stale.stdout + stale.stderr)
            self.assertEqual(target.read_bytes(), b"sentinel\n")
            missing_target = run_cli("--input", str(FIXTURES[0]), "--check", str(temp / "missing-target.json"))
            self.assertNotEqual(missing_target.returncode, 0)
            self.assertIn("reviewer_action_queue_check=failed", missing_target.stderr)
            self.assertNotIn(temp_dir, missing_target.stdout + missing_target.stderr)
            self.assertNotIn("/home/", missing_target.stdout + missing_target.stderr)

    def test_output_and_check_are_mutually_exclusive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "out.json"
            result = run_cli("--input", str(FIXTURES[0]), "--output", str(output), "--check", str(REPORTS[0]))
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
