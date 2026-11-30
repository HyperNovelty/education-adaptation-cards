from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

from scripts import render_review_bundle_index_html as index

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render_review_bundle_index_html.py"
ARTIFACT = ROOT / "examples/rendered/public_domain_review_bundle_index.html"


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._text[0] if self._text else "", self._href))
            self._href = None


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=ROOT, text=True, capture_output=True,
        env={"PYTHONDONTWRITEBYTECODE": "1", **os.environ}, check=False,
    )


class ReviewBundleIndexHtmlTests(unittest.TestCase):
    def test_checked_in_artifact_is_exact_and_deterministic(self) -> None:
        first = run_cli()
        second = run_cli()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(first.stdout.encode(), ARTIFACT.read_bytes())
        self.assertEqual(run_cli("--check", str(ARTIFACT)).returncode, 0)

    def test_explicit_order_and_relative_local_links(self) -> None:
        parser = LinkParser()
        parser.feed(ARTIFACT.read_text(encoding="utf-8"))
        self.assertEqual(tuple(label for label, _ in parser.links), tuple(entry[1] for entry in index.INVENTORY))
        self.assertEqual(
            tuple(href for _, href in parser.links),
            ("../education_cards.public_domain_folder_dossier.json", "public_domain_dossier_evidence_coverage.json",
             "public_domain_review_boundaries.json", "public_domain_learner_inquiry_status.json",
             "public_domain_assessment_gate_status.json", "public_domain_reviewer_action_queue.json",
             "public_domain_learning_dossier.md", "public_domain_learning_dossier.html",
             "public_domain_reviewer_action_queue.html", "public_domain_review_bundle_manifest.json"),
        )
        self.assertNotIn(index.INDEX_PATH, [entry[0] for entry in index.INVENTORY])

    def test_render_escapes_inventory_labels_and_types(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "target.txt").write_text("x", encoding="utf-8")
            inventory = (("target.txt", '<label & "quoted">', "type <safe>"),)
            with patch.object(index, "INVENTORY", inventory):
                rendered = index.render_html(root, root / "index.html")
            self.assertIn("&lt;label &amp; &quot;quoted&quot;&gt;", rendered)
            self.assertIn("type &lt;safe&gt;", rendered)
            self.assertIn('href="target.txt"', rendered)

    def test_missing_and_non_regular_targets_fail_before_render(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(index, "INVENTORY", (("missing.txt", "Missing", "text"),)):
                with self.assertRaises(index.IndexError):
                    index.render_html(root, root / "index.html")
            (root / "folder").mkdir()
            with patch.object(index, "INVENTORY", (("folder", "Folder", "directory"),)):
                with self.assertRaises(index.IndexError):
                    index.render_html(root, root / "index.html")

    def test_symlinked_target_and_parent_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "root"
            outside = Path(directory) / "outside.txt"
            root.mkdir()
            outside.write_text("outside", encoding="utf-8")
            try:
                (root / "link.txt").symlink_to(outside)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            with patch.object(index, "INVENTORY", (("link.txt", "Link", "text"),)):
                with self.assertRaises(index.IndexError):
                    index.render_html(root, root / "index.html")

    def test_unsafe_inventory_paths_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "target.txt").write_text("x", encoding="utf-8")
            for path in ("../target.txt", "/tmp/target.txt", "target\\file.txt"):
                with self.subTest(path=path), patch.object(index, "INVENTORY", ((path, "Target", "text"),)):
                    with self.assertRaises(index.IndexError):
                        index.render_html(root, root / "index.html")

    def test_stale_check_is_non_mutating(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "index.html"
            target.write_bytes(b"sentinel\n")
            before = target.read_bytes()
            result = run_cli("--check", str(target))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("stale", result.stderr)
            self.assertEqual(target.read_bytes(), before)

    def test_missing_check_target_is_non_mutating(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "missing.html"
            result = run_cli("--check", str(target))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unreadable", result.stderr)
            self.assertFalse(target.exists())

    def test_atomic_output_preserves_existing_target_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            target = folder / "index.html"
            target.write_bytes(b"keep\n")
            with patch.object(index.os, "replace", side_effect=OSError("blocked")):
                with self.assertRaises(index.IndexError):
                    index.atomic_write(target, b"new\n")
            self.assertEqual(target.read_bytes(), b"keep\n")
            self.assertEqual([path.name for path in folder.iterdir()], ["index.html"])

    def test_symlink_output_is_rejected_without_mutating_link_target(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            real = folder / "real.html"
            real.write_bytes(b"keep\n")
            target = folder / "index.html"
            try:
                target.symlink_to(real)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises(index.IndexError):
                index.atomic_write(target, b"new\n")
            self.assertEqual(real.read_bytes(), b"keep\n")

    def test_no_active_or_external_content(self) -> None:
        html = ARTIFACT.read_text(encoding="utf-8").lower()
        for forbidden in ("<script", "<form", "http://", "https://", "src=", " onload=", " onclick=", "<input", "<button"):
            self.assertNotIn(forbidden, html)
        self.assertIn("local review only", html)
        self.assertIn("navigation and orientation only", html)

    def test_output_and_check_are_mutually_exclusive(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = run_cli("--output", str(Path(directory) / "out.html"), "--check", str(ARTIFACT))
            self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
