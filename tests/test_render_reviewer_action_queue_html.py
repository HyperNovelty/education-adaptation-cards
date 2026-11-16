from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from education_adaptation_cards import load_json, validate_doc
from scripts.render_reviewer_action_queue_html import h

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/render_reviewer_action_queue_html.py"
FIXTURE = ROOT / "examples/education_cards.public_domain_folder_dossier.json"
ARTIFACT = ROOT / "examples/rendered/public_domain_reviewer_action_queue.html"


class QueueItemParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.items: list[dict[str, str]] = []
        self._item: dict[str, str] | None = None
        self._field: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "article" and attributes.get("class") == "queue-item":
            self._item = {}
        elif self._item is not None and tag == "span" and attributes.get("class") == "id":
            self._field = "id"
            self._text = []
        elif self._item is not None and tag == "dt":
            self._field = "label"
            self._text = []
        elif self._item is not None and tag == "dd":
            self._field = "value"
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._field is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._item is None:
            return
        if tag == "span" and self._field == "id":
            self._field = None
            self._item["ID"] = "".join(self._text)
        elif tag == "dt":
            self._field = "label"
            self._item["_label"] = "".join(self._text)
        elif tag == "dd":
            self._field = None
            self._item[self._item.pop("_label")] = "".join(self._text)
        elif tag == "article":
            self.items.append(self._item)
            self._item = None


EXPECTED_ITEMS = (
    ("packet:alice_public_domain_folder_dossier", "draft_only", "review_packet.packet_status"),
    ("dossier:mission_source_to_claim", "needs_human_review", "learning_dossier.learning_mission.review_state"),
    ("dossier_gate:gate_folder_evidence_review", "needs_human_review", "learning_dossier.review_gate.status"),
    ("card:teacher_card_alice_source_folder", "needs_human_review", "education_adaptation_cards[0].human_review.status"),
    ("card:student_card_alice_source_check", "needs_human_review", "education_adaptation_cards[1].human_review.status"),
    ("card:assessment_gate_card_alice_folder", "needs_human_review", "education_adaptation_cards[2].human_review.status"),
    ("gate:assessment_gate_card_alice_folder:folder_evidence_linked", "needs_review", "education_adaptation_cards[2].assessment_gates[1].gate_status"),
)


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
        env={"PYTHONDONTWRITEBYTECODE": "1", **os.environ},
    )


class ReviewerActionQueueHtmlTests(unittest.TestCase):
    def test_checked_in_artifact_is_fresh_and_repeated_output_is_identical(self) -> None:
        first = run_cli("--input", str(FIXTURE))
        second = run_cli("--input", str(FIXTURE))
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(first.stdout.encode(), ARTIFACT.read_bytes())
        checked = run_cli("--input", str(FIXTURE), "--check", str(ARTIFACT))
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn("reviewer_action_queue_html_check=ok", checked.stdout)

    def test_public_domain_order_count_and_bindings_are_visible(self) -> None:
        html = ARTIFACT.read_text(encoding="utf-8")
        parser = QueueItemParser()
        parser.feed(html)
        self.assertEqual(len(parser.items), 7)
        self.assertEqual(
            tuple((item["ID"], item["Reason"], item["Location"]) for item in parser.items),
            EXPECTED_ITEMS,
        )
        self.assertEqual(parser.items[2]["Evidence required IDs"], "evidence_source_id_present, evidence_boundary_label_present")
        self.assertEqual(parser.items[6]["Evidence required"], "Practice evidence output IDs, Review gate evidence required IDs")
        self.assertEqual(html.count('<article class="queue-item">'), 7)
        self.assertIn('<dt>Total pending items</dt><dd>7</dd>', html)
        self.assertIn('<dt>Counts by kind</dt><dd>packet_review: 1, dossier_review_state: 1, dossier_review_gate: 1, card_review: 3, assessment_gate: 1</dd>', html)
        self.assertIn('<dt>Counts by reason</dt><dd>draft_only: 1, needs_human_review: 5, needs_review: 1</dd>', html)
        self.assertIn("This is a local human-review convenience surface only; items are not scoring, grading, diagnosis, profiling, readiness, approval, or deployment authority.", html)

    def test_validator_valid_synthetic_fixture_escapes_queue_values(self) -> None:
        doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
        source_id = '<source & "bound">'
        dossier_source = doc["learning_dossier"]["source_reference_sheet"][0]["source_id"]
        doc["learning_dossier"]["source_reference_sheet"][0]["source_id"] = source_id
        for card in doc["education_adaptation_cards"]:
            binding = card["source_binding"]["allowed_source_ids"]
            binding[:] = [source_id if value == dossier_source else value for value in binding]
            for question in card.get("learner_questions", []):
                question["source_ids"] = [source_id if value == dossier_source else value for value in question["source_ids"]]
            for evidence in card.get("misconception_evidence", []):
                evidence["source_ids"] = [source_id if value == dossier_source else value for value in evidence["source_ids"]]
        def replace_source(value: object) -> object:
            if isinstance(value, dict):
                return {key: replace_source(item) for key, item in value.items()}
            if isinstance(value, list):
                return [replace_source(item) for item in value]
            return source_id if value == dossier_source else value

        doc = replace_source(doc)
        question = doc["education_adaptation_cards"][1]["learner_questions"][0]
        question["question_status"] = "partially_sourced"
        question["source_ids"] = [source_id]
        validate_doc(doc, "synthetic.json")
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "synthetic.json"
            source.write_text(json.dumps(doc), encoding="utf-8")
            result = run_cli("--input", str(source))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("&lt;source &amp; &quot;bound&quot;&gt;", result.stdout)
        self.assertNotIn(source_id, result.stdout)
        self.assertNotIn("<source", result.stdout)

    def test_validator_valid_absolute_path_values_are_redacted_in_queue_bindings(self) -> None:
        path_values = (
            "/private/review/source.txt",
            r"C:\Users\review\source.txt",
            r"\\server\share\review\source.txt",
        )
        for path_value in path_values:
            with self.subTest(path_value=path_value):
                doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
                original_source = doc["learning_dossier"]["source_reference_sheet"][0]["source_id"]
                doc["learning_dossier"]["source_reference_sheet"][0]["source_id"] = path_value

                def replace_source(value: object) -> object:
                    if isinstance(value, dict):
                        return {key: replace_source(item) for key, item in value.items()}
                    if isinstance(value, list):
                        return [replace_source(item) for item in value]
                    return path_value if value == original_source else value

                doc = replace_source(doc)
                question = doc["education_adaptation_cards"][1]["learner_questions"][0]
                question["question_status"] = "partially_sourced"
                question["source_ids"] = [path_value]
                doc["education_adaptation_cards"][2]["assessment_gates"][1]["evidence_required"][0] = path_value
                validate_doc(doc, "synthetic.json")
                with tempfile.TemporaryDirectory() as temp_dir:
                    source = Path(temp_dir) / "synthetic.json"
                    source.write_text(json.dumps(doc), encoding="utf-8")
                    result = run_cli("--input", str(source))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn(path_value, result.stdout)
                self.assertIn("[absolute path redacted]", result.stdout)

    def test_validator_valid_wrapped_absolute_path_values_redact_the_whole_value(self) -> None:
        path_values = (
            "URI_WRAPPED file:///private/review/source.txt URI_SUFFIX",
            "POSIX_WRAPPED (/private/review/source.txt) POSIX_SUFFIX",
            r"WINDOWS_WRAPPED (C:\Users\review\source.txt) WINDOWS_SUFFIX",
            r"UNC_WRAPPED (\\server\share\review\source.txt) UNC_SUFFIX",
        )
        for path_value in path_values:
            with self.subTest(path_value=path_value):
                doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
                original_source = doc["learning_dossier"]["source_reference_sheet"][0]["source_id"]
                doc["learning_dossier"]["source_reference_sheet"][0]["source_id"] = path_value

                def replace_source(value: object) -> object:
                    if isinstance(value, dict):
                        return {key: replace_source(item) for key, item in value.items()}
                    if isinstance(value, list):
                        return [replace_source(item) for item in value]
                    return path_value if value == original_source else value

                doc = replace_source(doc)
                question = doc["education_adaptation_cards"][1]["learner_questions"][0]
                question["question_status"] = "partially_sourced"
                question["source_ids"] = [path_value]
                doc["education_adaptation_cards"][2]["assessment_gates"][1]["evidence_required"][0] = path_value
                validate_doc(doc, "synthetic.json")
                with tempfile.TemporaryDirectory() as temp_dir:
                    source = Path(temp_dir) / "synthetic.json"
                    source.write_text(json.dumps(doc), encoding="utf-8")
                    result = run_cli("--input", str(source))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn(path_value, result.stdout)
                self.assertNotIn("URI_WRAPPED", result.stdout)
                self.assertNotIn("POSIX_WRAPPED", result.stdout)
                self.assertNotIn("WINDOWS_WRAPPED", result.stdout)
                self.assertNotIn("UNC_WRAPPED", result.stdout)
                self.assertNotIn("URI_SUFFIX", result.stdout)
                self.assertNotIn("POSIX_SUFFIX", result.stdout)
                self.assertNotIn("WINDOWS_SUFFIX", result.stdout)
                self.assertNotIn("UNC_SUFFIX", result.stdout)
                self.assertIn("[absolute path redacted]", result.stdout)

    def test_display_sanitization_does_not_redact_https_urls(self) -> None:
        self.assertEqual(h("https://example.com/source"), "https://example.com/source")

    def test_no_active_content_or_remote_resources_in_checked_in_artifact(self) -> None:
        html = ARTIFACT.read_text(encoding="utf-8").lower()
        for forbidden in ("<script", "http://", "https://", "<form", "<input", "<button", " onload=", " onclick=", " onerror="):
            self.assertNotIn(forbidden, html)

    def test_fail_closed_inputs_do_not_traceback_leak_paths_or_mutate_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            malformed = directory / "malformed.json"; malformed.write_text("{", encoding="utf-8")
            non_object = directory / "array.json"; non_object.write_text("[]", encoding="utf-8")
            invalid = directory / "invalid.json"; invalid.write_text('{"safety_mode":"wrong"}', encoding="utf-8")
            invalid_utf8 = directory / "invalid_utf8.json"; invalid_utf8.write_bytes(b'{"x":\xff}')
            target = directory / "target.html"; target.write_bytes(b"sentinel\n")
            for source in (malformed, non_object, invalid, invalid_utf8, directory / "missing.json"):
                result = run_cli("--input", str(source), "--check", str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn(temp_dir, result.stdout + result.stderr)
                self.assertNotIn("/home/", result.stdout + result.stderr)
                self.assertEqual(target.read_bytes(), b"sentinel\n")
            stale = run_cli("--input", str(FIXTURE), "--check", str(target))
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("reviewer_action_queue_html_check=stale", stale.stderr)
            self.assertEqual(target.read_bytes(), b"sentinel\n")
            missing_target = run_cli("--input", str(FIXTURE), "--check", str(directory / "missing-target.html"))
            self.assertNotEqual(missing_target.returncode, 0)
            self.assertIn("unreadable_target", missing_target.stderr)

    def test_output_is_atomic_and_successful(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "queue.html"
            result = run_cli("--input", str(FIXTURE), "--output", str(target))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(target.read_bytes(), ARTIFACT.read_bytes())

    def test_output_and_check_are_mutually_exclusive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "out.html"
            result = run_cli("--input", str(FIXTURE), "--output", str(output), "--check", str(ARTIFACT))
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
