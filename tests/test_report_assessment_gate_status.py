from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/report_assessment_gate_status.py"
FIXTURES = [
    ROOT / "examples/education_cards.minimal.json",
    ROOT / "examples/education_cards.review_packet_fixture.json",
    ROOT / "examples/education_cards.public_domain_folder_dossier.json",
]
REPORTS = [
    ROOT / "examples/rendered/minimal_assessment_gate_status.json",
    ROOT / "examples/rendered/review_packet_assessment_gate_status.json",
    ROOT / "examples/rendered/public_domain_assessment_gate_status.json",
]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


class AssessmentGateStatusReportTests(unittest.TestCase):
    def test_checked_in_reports_have_exact_stable_structure_and_counts(self) -> None:
        expected = {
            "minimal_assessment_gate_status.json": ("synthetic_review_packet_minimal", "examples/education_cards.minimal.json", 2, False, 3),
            "review_packet_assessment_gate_status.json": ("voice_to_source_synthetic_packet_edu_mock", "examples/education_cards.review_packet_fixture.json", 4, False, 3),
            "public_domain_assessment_gate_status.json": ("alice_public_domain_folder_dossier", "examples/education_cards.public_domain_folder_dossier.json", 2, True, 3),
        }
        for report_path in REPORTS:
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(
                list(report),
                ["report_type", "report_version", "source_path", "packet_id", "boundary_statement",
                 "assessment_cards", "dossier_review_gate", "attention_items", "counts"],
            )
            packet_id, source_path, gate_count, has_dossier_gate, attention_count = expected[report_path.name]
            self.assertEqual(report["report_type"], "education_adaptation_cards.assessment_gate_status")
            self.assertEqual(report["report_version"], "1.0")
            self.assertEqual(report["packet_id"], packet_id)
            self.assertEqual(report["source_path"], source_path)
            self.assertEqual(len(report["assessment_cards"]), 1)
            self.assertEqual(report["assessment_cards"][0]["card_type"], "assessment_gate_card")
            self.assertEqual(len(report["assessment_cards"][0]["assessment_gates"]), gate_count)
            self.assertEqual(bool(report["dossier_review_gate"]), has_dossier_gate)
            self.assertEqual(report["counts"]["attention_items"], attention_count)
            self.assertEqual(report["counts"]["assessment_gates"], gate_count)
            self.assertIn("not scores", report["boundary_statement"])
            self.assertIn("deployment authorization", report["boundary_statement"])

    def test_freshness_is_deterministic_for_all_three_fixtures(self) -> None:
        for fixture, report in zip(FIXTURES, REPORTS):
            first = run_cli("--input", str(fixture), "--format", "json")
            second = run_cli("--input", str(fixture), "--format", "json")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(first.stdout, report.read_text(encoding="utf-8"))
            checked = run_cli("--input", str(fixture), "--check", str(report))
            self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_order_and_attention_semantics_for_synthetic_status_mutations(self) -> None:
        doc = json.loads(FIXTURES[0].read_text(encoding="utf-8"))
        card = next(c for c in doc["education_adaptation_cards"] if c["card_type"] == "assessment_gate_card")
        card["human_review"]["status"] = "draft_only"
        card["assessment_gates"][0]["gate_status"] = "fail"
        card["assessment_gates"][1]["gate_status"] = "not_run"
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "synthetic.json"
            source.write_text(json.dumps(doc), encoding="utf-8")
            result = run_cli("--input", str(source), "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual([g["gate_id"] for g in report["assessment_cards"][0]["assessment_gates"]],
                         ["source_support_gate", "classroom_safety_gate"])
        self.assertEqual([item["reason"] for item in report["attention_items"]], ["draft_only", "fail", "not_run"])
        self.assertEqual(report["counts"]["assessment_gates_by_status"]["fail"], 1)
        self.assertEqual(report["counts"]["assessment_gates_by_status"]["not_run"], 1)

    def test_dossier_gate_attention_is_not_approval_or_readiness(self) -> None:
        report = json.loads(REPORTS[2].read_text(encoding="utf-8"))
        gate = report["dossier_review_gate"]
        self.assertEqual(gate["status"], "needs_human_review")
        self.assertEqual(gate["evidence_required_ids"], ["evidence_source_id_present", "evidence_boundary_label_present"])
        self.assertEqual(report["attention_items"][-1]["kind"], "dossier_review_gate")
        self.assertNotIn("approval", json.dumps(report["attention_items"]))
        self.assertNotIn("readiness", json.dumps(report["attention_items"]))

    def test_invalid_inputs_and_stale_check_do_not_mutate_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            malformed = temp / "malformed.json"
            malformed.write_text("{", encoding="utf-8")
            non_object = temp / "array.json"
            non_object.write_text("[]", encoding="utf-8")
            invalid = temp / "invalid.json"
            invalid.write_text(json.dumps({"safety_mode": "wrong"}), encoding="utf-8")
            target = temp / "target.json"
            target.write_text("sentinel\n", encoding="utf-8")
            for source in (malformed, non_object, invalid):
                result = run_cli("--input", str(source), "--check", str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("assessment_gate_status_report=failed", result.stderr)
                self.assertEqual(target.read_text(encoding="utf-8"), "sentinel\n")
            result = run_cli("--input", str(FIXTURES[0]), "--check", str(target))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("assessment_gate_status_check=stale", result.stderr)
            self.assertEqual(target.read_text(encoding="utf-8"), "sentinel\n")

    def test_invalid_utf8_fails_closed_without_mutating_check_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "invalid_utf8.json"
            target = Path(temp_dir) / "target.json"
            source.write_bytes(b'{"safety_mode": "wrong", \xff}')
            target.write_bytes(b"sentinel\n")

            result = run_cli("--input", str(source), "--check", str(target))

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("assessment_gate_status_report=failed", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(target.read_bytes(), b"sentinel\n")

    def test_output_and_check_are_mutually_exclusive_and_paths_are_repo_relative(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "out.json"
            result = run_cli("--input", str(FIXTURES[0]), "--output", str(output), "--check", str(REPORTS[0]))
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())
        for report in REPORTS:
            self.assertFalse(json.loads(report.read_text(encoding="utf-8"))["source_path"].startswith("/"))


if __name__ == "__main__":
    unittest.main()
