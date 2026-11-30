import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import build_review_bundle_manifest as manifest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_review_bundle_manifest.py"
TARGET = ROOT / "examples" / "rendered" / "public_domain_review_bundle_manifest.json"
EXPECTED_INVENTORY = (
    ("examples/education_cards.public_domain_folder_dossier.json", "source_fixture"),
    ("examples/rendered/public_domain_dossier_evidence_coverage.json", "review_json"),
    ("examples/rendered/public_domain_review_boundaries.json", "review_json"),
    ("examples/rendered/public_domain_learner_inquiry_status.json", "review_json"),
    ("examples/rendered/public_domain_assessment_gate_status.json", "review_json"),
    ("examples/rendered/public_domain_reviewer_action_queue.json", "review_json"),
    ("examples/rendered/public_domain_learning_dossier.md", "review_markdown"),
    ("examples/rendered/public_domain_learning_dossier.html", "review_html"),
    ("examples/rendered/public_domain_reviewer_action_queue.html", "review_html"),
    ("examples/rendered/public_domain_review_bundle_index.html", "review_html"),
)


class ReviewBundleManifestTests(unittest.TestCase):
    def test_inventory_is_explicit_and_exact(self):
        self.assertEqual(manifest.INVENTORY, EXPECTED_INVENTORY)
        self.assertEqual(EXPECTED_INVENTORY, tuple((entry["path"], entry["kind"]) for entry in manifest.build_manifest()["files"]))
        self.assertNotIn(manifest.MANIFEST_PATH, [path for path, _ in manifest.INVENTORY])

    def test_render_is_deterministic_and_trailing_newline(self):
        self.assertEqual(manifest.render_json(manifest.build_manifest()), manifest.render_json(manifest.build_manifest()))
        self.assertTrue(manifest.render_json(manifest.build_manifest()).endswith("\n"))

    def test_entries_have_known_hash_shape_and_expected_bytes(self):
        report = manifest.build_manifest()
        self.assertEqual(report["report_type"], "education_adaptation_cards.review_bundle_manifest")
        self.assertIn("File integrity is not evidence truth", report["boundary"])
        for entry in report["files"]:
            data = (ROOT / entry["path"]).read_bytes()
            self.assertEqual(entry["bytes"], len(data))
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest())

    def test_missing_and_tampered_members_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory)
            member = temp_root / "member.txt"
            member.write_bytes(b"original")
            with patch.object(manifest, "ROOT", temp_root):
                self.assertEqual(manifest.build_manifest((("member.txt", "test"),))["files"][0]["bytes"], 8)
                member.unlink()
                with self.assertRaises(manifest.ManifestError):
                    manifest.build_manifest((("member.txt", "test"),))
                member.write_bytes(b"tampered")
                self.assertNotEqual(
                    manifest.build_manifest((("member.txt", "test"),))["files"][0]["sha256"],
                    hashlib.sha256(b"original").hexdigest(),
                )

    def test_unsafe_outside_duplicate_and_self_reference_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory)
            (temp_root / "member.txt").write_bytes(b"x")
            with patch.object(manifest, "ROOT", temp_root):
                for path in ("../member.txt", "/tmp/member.txt", "member\\file.txt"):
                    with self.subTest(path=path), self.assertRaises(manifest.ManifestError):
                        manifest.build_manifest(((path, "test"),))
                with self.assertRaises(manifest.ManifestError):
                    manifest.build_manifest((("member.txt", "test"), ("member.txt", "test")))
                with patch.object(manifest, "MANIFEST_PATH", "member.txt"):
                    with self.assertRaises(manifest.ManifestError):
                        manifest.build_manifest((("member.txt", "test"),))

    def test_directory_and_symlink_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory)
            (temp_root / "folder").mkdir()
            (temp_root / "real.txt").write_bytes(b"x")
            link = temp_root / "link.txt"
            try:
                link.symlink_to(temp_root / "real.txt")
            except (NotImplementedError, OSError):
                link = None
            with patch.object(manifest, "ROOT", temp_root):
                with self.assertRaises(manifest.ManifestError):
                    manifest.build_manifest((("folder", "test"),))
                if link is not None:
                    with self.assertRaises(manifest.ManifestError):
                        manifest.build_manifest((("link.txt", "test"),))

    def test_symlinked_member_parent_cannot_escape_bundle_root(self):
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory) / "root"
            outside = Path(directory) / "outside"
            temp_root.mkdir()
            outside.mkdir()
            (outside / "member.txt").write_bytes(b"outside")
            try:
                (temp_root / "nested").symlink_to(outside, target_is_directory=True)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises(manifest.ManifestError):
                manifest.build_manifest((("nested/member.txt", "test"),), temp_root)

    def test_symlinked_bundle_root_path_component_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            real = base / "real"
            real.mkdir()
            (real / "member.txt").write_bytes(b"x")
            try:
                link = base / "root-link"
                link.symlink_to(real, target_is_directory=True)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises(manifest.ManifestError):
                manifest.build_manifest((("member.txt", "test"),), link)

    def test_unsupported_secure_io_fails_closed(self):
        with patch.object(manifest, "_safe_posix", return_value=False):
            with self.assertRaisesRegex(manifest.ManifestError, "secure descriptor-relative I/O unsupported"):
                manifest.build_manifest((("member.txt", "test"),), ROOT)

    def test_check_missing_stale_malformed_and_non_mutating(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "manifest.json"
            missing = subprocess.run([sys.executable, str(SCRIPT), "--check", str(target)], capture_output=True, text=True)
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("missing", missing.stderr)
            target.write_bytes(b"not json")
            before = target.read_bytes()
            malformed = subprocess.run([sys.executable, str(SCRIPT), "--check", str(target)], capture_output=True, text=True)
            self.assertNotEqual(malformed.returncode, 0)
            self.assertIn("invalid_json", malformed.stderr)
            self.assertEqual(target.read_bytes(), before)
            target.write_text("{}\n", encoding="utf-8")
            stale = subprocess.run([sys.executable, str(SCRIPT), "--check", str(target)], capture_output=True, text=True)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("stale", stale.stderr)
            self.assertEqual(target.read_text(encoding="utf-8"), "{}\n")

    def test_tampered_listed_member_is_stale_without_mutating_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory) / "root"
            target = Path(directory) / "manifest.json"
            for relative_path, _ in EXPECTED_INVENTORY:
                source = ROOT / relative_path
                destination = temp_root / relative_path
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            with patch.object(manifest, "ROOT", temp_root):
                rendered = manifest.render_json(manifest.build_manifest(EXPECTED_INVENTORY))
                target.write_text(rendered, encoding="utf-8")
                before = target.read_bytes()
                self.assertEqual(manifest._check_target(target, rendered), 0)
                (temp_root / EXPECTED_INVENTORY[0][0]).write_bytes(b"tampered")
                stale_rendered = manifest.render_json(manifest.build_manifest(EXPECTED_INVENTORY))
                self.assertNotEqual(stale_rendered, rendered)
                self.assertEqual(manifest._check_target(target, stale_rendered), 1)
                self.assertEqual(target.read_bytes(), before)

    def test_output_target_symlink_is_refused_without_temporary_residue(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            real_target = folder / "real.json"
            real_target.write_text("keep\n", encoding="utf-8")
            target = folder / "manifest.json"
            try:
                target.symlink_to(real_target)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            before = sorted(path.name for path in folder.iterdir())
            with self.assertRaises(manifest.ManifestError):
                manifest._atomic_write(target, "changed\n")
            self.assertEqual(real_target.read_text(encoding="utf-8"), "keep\n")
            self.assertEqual(sorted(path.name for path in folder.iterdir()), before)

    def test_target_replaced_as_entry_if_swapped_to_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            target = folder / "manifest.json"
            swapped = folder / "swapped.json"
            target.write_text("old\n", encoding="utf-8")
            swapped.write_text("keep\n", encoding="utf-8")
            original_replace = manifest.os.replace

            def swap_then_replace(source, destination, **kwargs):
                target.unlink()
                target.symlink_to(swapped)
                return original_replace(source, destination, **kwargs)

            with patch.object(manifest.os, "replace", side_effect=swap_then_replace):
                manifest._atomic_write(target, "new\n")
            self.assertEqual(target.read_text(encoding="utf-8"), "new\n")
            self.assertEqual(swapped.read_text(encoding="utf-8"), "keep\n")

    def test_output_and_check_symlinked_parents_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            real = base / "real"
            real.mkdir()
            try:
                (base / "output-link").symlink_to(real, target_is_directory=True)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises((manifest.ManifestError, OSError)):
                manifest._atomic_write(base / "output-link" / "manifest.json", "x\n")
            check = base / "output-link" / "manifest.json"
            self.assertEqual(manifest._check_target(check, "x\n"), 1)

    def test_private_absolute_paths_are_not_emitted(self):
        rendered = manifest.render_json(manifest.build_manifest())
        self.assertNotIn(str(ROOT), rendered)
        self.assertNotIn("/home/", rendered)
        self.assertNotIn("\\", rendered)

    def test_checked_in_manifest_is_exact(self):
        self.assertEqual(TARGET.read_text(encoding="utf-8"), manifest.render_json(manifest.build_manifest()))

    def test_cli_check_reads_a_real_copied_root_and_detects_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory) / "copied"
            shutil.copytree(ROOT, copied, symlinks=True)
            copied_target = copied / "examples" / "rendered" / TARGET.name
            checked = subprocess.run(
                [sys.executable, str(SCRIPT), "--bundle-root", str(copied), "--check", str(copied_target)],
                capture_output=True, text=True,
            )
            self.assertEqual(checked.returncode, 0, checked.stderr)
            before = copied_target.read_bytes()
            member = copied / EXPECTED_INVENTORY[0][0]
            member.write_bytes(b"tampered copied member")
            stale = subprocess.run(
                [sys.executable, str(SCRIPT), "--bundle-root", str(copied), "--check", str(copied_target)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("stale", stale.stderr)
            self.assertEqual(copied_target.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
