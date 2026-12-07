from __future__ import annotations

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

from scripts import audit_review_bundle as audit

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "audit_review_bundle.py"
TARGET = ROOT / "examples" / "rendered" / "public_domain_review_bundle_audit.json"


class ReviewBundleAuditTests(unittest.TestCase):
    def copied_bundle(self) -> tuple[tempfile.TemporaryDirectory[str], Path, Path, Path]:
        holder = tempfile.TemporaryDirectory()
        root = Path(holder.name) / "repo"
        shutil.copytree(ROOT, root, symlinks=True)
        return holder, root, root / audit.MANIFEST_PATH, root / audit.INDEX_PATH

    def refresh_index_manifest(self, manifest: Path, index: Path) -> None:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        index_entry = next(entry for entry in data["files"] if entry["path"] == audit.INDEX_PATH)
        content = index.read_bytes()
        index_entry["bytes"] = len(content)
        index_entry["sha256"] = hashlib.sha256(content).hexdigest()
        manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def test_checked_in_report_is_deterministic(self) -> None:
        holder, root, manifest, index = self.copied_bundle()
        try:
            first = audit.render_json(audit.audit_bundle(manifest, index, root))
            second = audit.render_json(audit.audit_bundle(manifest, index, root))
            self.assertEqual(first, second)
            self.assertEqual(TARGET.read_text(encoding="utf-8"), first)
        finally:
            holder.cleanup()

    def test_manifest_member_hash_and_byte_tamper_fails(self) -> None:
        holder, root, manifest, index = self.copied_bundle()
        try:
            member = root / audit.manifest_builder.INVENTORY[0][0]
            member.write_bytes(b"tampered")
            with self.assertRaisesRegex(audit.AuditError, "identity mismatch"):
                audit.audit_bundle(manifest, index, root)
        finally:
            holder.cleanup()

    def test_malformed_manifest_duplicate_and_unexpected_member_fail(self) -> None:
        holder, root, manifest, index = self.copied_bundle()
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            data["files"] = [data["files"][0], data["files"][0]]
            manifest.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(audit.AuditError, "duplicate"):
                audit.audit_bundle(manifest, index, root)
            manifest.write_text("not json", encoding="utf-8")
            with self.assertRaisesRegex(audit.AuditError, "malformed manifest"):
                audit.audit_bundle(manifest, index, root)
        finally:
            holder.cleanup()

    def test_index_duplicate_unsafe_missing_and_escaping_links_fail(self) -> None:
        mutations = (
            ("public_domain_review_bundle_manifest.json", "duplicate"),
            ("public_domain_review_bundle_manifest.json?x=1", "unsafe"),
            ("missing.json", "index target"),
            ("../../../outside.json", "escapes"),
        )
        for href, expected in mutations:
            with self.subTest(href=href):
                holder, root, manifest, index = self.copied_bundle()
                try:
                    html = index.read_text(encoding="utf-8")
                    if href == "public_domain_review_bundle_manifest.json":
                        html = html.replace('href="public_domain_review_bundle_manifest.json"', 'href="public_domain_review_bundle_manifest.json"', 1)
                        html = html.replace("</ul>", '<li><a href="public_domain_review_bundle_manifest.json">duplicate</a></li></ul>')
                    else:
                        html = html.replace("public_domain_review_bundle_manifest.json", href, 1)
                    index.write_text(html, encoding="utf-8")
                    self.refresh_index_manifest(manifest, index)
                    with self.assertRaisesRegex(audit.AuditError, expected):
                        audit.audit_bundle(manifest, index, root)
                finally:
                    holder.cleanup()

    def test_active_external_and_unsafe_content_fail(self) -> None:
        for fragment, expected in (
            ("<script>alert(1)</script>", "active tag"),
            ("<form action='x'><input></form>", "active tag"),
            ("<a href='https://example.invalid'>x</a>", "external"),
            ("<a href='javascript:alert(1)'>x</a>", "external"),
            ("<div onclick='alert(1)'>x</div>", "event handler"),
            ("<svg><image xlink:href='https://example.invalid/x'></image></svg>", "active tag"),
            ("<div xlink:href='local.html'>x</div>", "namespaced attribute"),
            ("<svg:image href='local.html'></svg:image>", "namespaced tag"),
            ("<math><annotation-xml encoding='application/xhtml+xml'>x</annotation-xml></math>", "active tag"),
        ):
            with self.subTest(fragment=fragment):
                holder, root, manifest, index = self.copied_bundle()
                try:
                    index.write_text(index.read_text(encoding="utf-8").replace("</body>", fragment + "</body>"), encoding="utf-8")
                    self.refresh_index_manifest(manifest, index)
                    with self.assertRaisesRegex(audit.AuditError, expected):
                        audit.audit_bundle(manifest, index, root)
                finally:
                    holder.cleanup()

    def test_descriptor_read_rejects_deterministic_directory_swap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "bundle"
            nested = root / "nested"
            nested.mkdir(parents=True)
            (nested / "member.txt").write_text("bound", encoding="utf-8")
            outside = Path(directory) / "outside"
            outside.mkdir()
            (outside / "member.txt").write_text("escaped", encoding="utf-8")
            root_fd = audit._open_absolute_directory(root)
            try:
                nested.rename(root / "nested-real")
                try:
                    nested.symlink_to(outside, target_is_directory=True)
                except (NotImplementedError, OSError):
                    self.skipTest("symlinks unavailable")
                with self.assertRaisesRegex(audit.AuditError, "missing or unreadable"):
                    audit._read_member(root_fd, "nested/member.txt", "swapped member")
            finally:
                os.close(root_fd)

    def test_symlink_and_non_regular_targets_fail(self) -> None:
        holder, root, manifest, index = self.copied_bundle()
        try:
            target = root / "examples" / "rendered" / "public_domain_learning_dossier.md"
            outside = root / "outside.md"
            outside.write_text("outside", encoding="utf-8")
            target.unlink()
            try:
                target.symlink_to(outside)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            with self.assertRaisesRegex(audit.AuditError, "symlink"):
                audit.audit_bundle(manifest, index, root)
            target.unlink()
            target.mkdir()
            with self.assertRaisesRegex(audit.AuditError, "regular"):
                audit.audit_bundle(manifest, index, root)
        finally:
            holder.cleanup()

    def test_check_is_exact_byte_stale_and_non_mutating(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "audit.json"
            target.write_bytes(b"stale\n")
            before = target.read_bytes()
            result = subprocess.run([sys.executable, str(SCRIPT), "--check", str(target)], cwd=ROOT, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("stale", result.stderr)
            self.assertEqual(target.read_bytes(), before)

    def test_atomic_write_failure_preserves_target_and_no_temp(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "audit.json"
            target.write_bytes(b"keep\n")
            with patch.object(audit.os, "replace", side_effect=OSError("blocked")):
                with self.assertRaises(OSError):
                    audit._atomic_write(target, "new\n")
            self.assertEqual(target.read_bytes(), b"keep\n")
            self.assertEqual([path.name for path in Path(directory).iterdir()], ["audit.json"])

    def test_boundary_and_report_are_path_independent(self) -> None:
        report = audit.audit_bundle(ROOT / audit.MANIFEST_PATH, ROOT / audit.INDEX_PATH, ROOT)
        rendered = audit.render_json(report)
        self.assertIn("does not establish evidence truth", rendered)
        self.assertIn("educational quality", rendered)
        self.assertIn("deployment permission", rendered)
        self.assertNotIn(str(ROOT), rendered)
        self.assertEqual(hashlib.sha256(rendered.encode()).hexdigest(), hashlib.sha256(TARGET.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
