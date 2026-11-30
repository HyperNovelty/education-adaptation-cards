#!/usr/bin/env python3
"""Render the explicit public-domain review bundle as offline HTML."""
from __future__ import annotations

import argparse
import os
import secrets
import stat
import sys
from html import escape
from pathlib import Path, PurePosixPath
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "examples/rendered/public_domain_review_bundle_index.html"
INDEX_PATH = "examples/rendered/public_domain_review_bundle_index.html"

INVENTORY: tuple[tuple[str, str, str], ...] = (
    ("examples/education_cards.public_domain_folder_dossier.json", "Source fixture", "JSON source fixture"),
    ("examples/rendered/public_domain_dossier_evidence_coverage.json", "Evidence coverage report", "JSON review report"),
    ("examples/rendered/public_domain_review_boundaries.json", "Review-boundary report", "JSON review-state report"),
    ("examples/rendered/public_domain_learner_inquiry_status.json", "Learner-inquiry report", "JSON review-state report"),
    ("examples/rendered/public_domain_assessment_gate_status.json", "Assessment-gate report", "JSON review-state report"),
    ("examples/rendered/public_domain_reviewer_action_queue.json", "Reviewer action queue", "JSON review-state report"),
    ("examples/rendered/public_domain_learning_dossier.md", "Learning dossier", "Markdown review dossier"),
    ("examples/rendered/public_domain_learning_dossier.html", "Learning dossier (HTML)", "HTML review surface"),
    ("examples/rendered/public_domain_reviewer_action_queue.html", "Reviewer action queue (HTML)", "HTML review surface"),
    ("examples/rendered/public_domain_review_bundle_manifest.json", "Exact-byte manifest", "JSON file-integrity manifest"),
)

BOUNDARY = (
    "Local review only. This index is navigation and orientation only; it is not scoring, grading, ranking, readiness, approval, or deployment authority."
)


class IndexError(Exception):
    """A fail-closed index preflight or output error."""


def _relative_path(value: str) -> PurePosixPath:
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise IndexError(f"unsafe inventory path: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise IndexError(f"unsafe inventory path: {value!r}")
    return path


def _lstat_no_symlink(path: Path, description: str) -> os.stat_result:
    try:
        info = os.lstat(path)
    except OSError as exc:
        raise IndexError(f"missing or unreadable {description}: {path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise IndexError(f"symlink {description}: {path}")
    return info


def _validate_root(root: Path) -> Path:
    absolute = Path(os.path.abspath(root))
    _lstat_no_symlink(absolute, "bundle root")
    if not absolute.is_dir():
        raise IndexError(f"bundle root is not a directory: {root}")
    return absolute


def _validate_member(root: Path, relative: str) -> Path:
    parts = _relative_path(relative).parts
    candidate = root.joinpath(*parts)
    current = root
    for part in parts[:-1]:
        current = current / part
        info = _lstat_no_symlink(current, "inventory parent")
        if not stat.S_ISDIR(info.st_mode):
            raise IndexError(f"non-directory inventory parent: {current}")
    info = _lstat_no_symlink(candidate, "inventory target")
    if not stat.S_ISREG(info.st_mode):
        raise IndexError(f"non-regular inventory target: {candidate}")
    return candidate


def _validate_inventory(root: Path, inventory: tuple[tuple[str, str, str], ...] | None = None) -> list[tuple[str, str, str, Path]]:
    inventory = INVENTORY if inventory is None else inventory
    seen: set[str] = set()
    checked: list[tuple[str, str, str, Path]] = []
    for relative, label, kind in inventory:
        normalized = _relative_path(relative).as_posix()
        if normalized in seen:
            raise IndexError(f"duplicate inventory target: {normalized}")
        if normalized == INDEX_PATH:
            raise IndexError("index self-reference")
        seen.add(normalized)
        checked.append((normalized, label, kind, _validate_member(root, normalized)))
    return checked


def _link_for(output: Path, target: Path, root: Path) -> str:
    try:
        link = os.path.relpath(target, output.parent)
    except ValueError as exc:
        raise IndexError("inventory target cannot be represented as a relative link") from exc
    if not link or os.path.isabs(link) or "\\" in link or "\x00" in link:
        raise IndexError(f"unsafe relative link: {link!r}")
    resolved = (output.parent / link).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise IndexError(f"relative link escapes bundle root: {link}") from exc
    return link.replace(os.sep, "/")


def _h(value: object) -> str:
    return escape(str(value), quote=True)


def render_html(root: Path = ROOT, output_path: Path = OUTPUT_PATH) -> str:
    root = _validate_root(root)
    output = Path(os.path.abspath(output_path))
    checked = _validate_inventory(root)
    rows = []
    for relative, label, kind, target in checked:
        link = _link_for(output, target, root)
        rows.append(
            f'<li><a href="{_h(link)}"><span class="label">{_h(label)}</span>'
            f'<span class="meta">{_h(kind)} · {_h(relative)}</span></a></li>'
        )
    css = """*{box-sizing:border-box}body{margin:0;background:#f4f1ea;color:#20252a;font:16px/1.55 Georgia,serif}main{max-width:1000px;margin:0 auto;padding:2rem 1.25rem 4rem}header,section{background:#fffdf8;border:1px solid #d8d1c4;border-radius:8px;padding:1.25rem;margin:0 0 1rem;box-shadow:0 2px 8px #20252a12}header{border-top:8px solid #315c58}.eyebrow,.meta{font:600 .78rem/1.3 Consolas,monospace;letter-spacing:.04em}.eyebrow{color:#315c58}.boundary{background:#fff1c9;border-left:4px solid #b77718;padding:.75rem}h1,h2{font-family:Arial,sans-serif;line-height:1.2}h1{font-size:2.1rem}h2{color:#315c58;border-bottom:1px solid #ded7ca;padding-bottom:.4rem}ul{list-style:none;padding:0;margin:0}li{border-bottom:1px solid #eee8dc}li:last-child{border-bottom:0}a{display:block;padding:.8rem .25rem;color:#315c58;text-decoration:none}a:hover,a:focus{text-decoration:underline}.label{display:block;font:600 1.05rem/1.3 Arial,sans-serif}.meta{display:block;color:#694f2e;margin-top:.2rem;overflow-wrap:anywhere}p{margin:.6rem 0}@media print{body{background:white}main{max-width:none;padding:.25in}header,section{break-inside:avoid;box-shadow:none}}"""
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_h('Public-domain review bundle')}</title>\n<style>{css}</style>\n"
        '</head>\n<body><main>'
        '<header><p class="eyebrow">OFFLINE PUBLIC-DOMAIN REVIEW BUNDLE</p>'
        '<h1>Review bundle index</h1>'
        f'<p class="boundary">{_h(BOUNDARY)}</p>'
        '<p>Use these local artifacts in the explicit order below. Each entry names the artifact purpose and type; links open repository-local files only.</p></header>'
        '<section><h2>Reviewer surfaces, in source order</h2><ul>' + ''.join(rows) + '</ul></section>'
        '</main></body>\n</html>\n'
    )


def _validate_output_path(path: Path) -> tuple[Path, str]:
    absolute = Path(os.path.abspath(path))
    parent = absolute.parent
    current = Path(absolute.anchor)
    for part in parent.parts[1:]:
        current /= part
        info = _lstat_no_symlink(current, "output parent")
        if not stat.S_ISDIR(info.st_mode):
            raise IndexError(f"output parent is not a directory: {current}")
    try:
        info = os.lstat(absolute)
    except FileNotFoundError:
        return parent, absolute.name
    except OSError as exc:
        raise IndexError(f"unreadable output target: {absolute}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise IndexError(f"symlink output target: {absolute}")
    if not stat.S_ISREG(info.st_mode):
        raise IndexError(f"non-regular output target: {absolute}")
    return parent, absolute.name


def atomic_write(path: Path, content: bytes) -> None:
    parent, basename = _validate_output_path(path)
    temporary_name: str | None = None
    descriptor: int | None = None
    parent_fd: int | None = None
    try:
        parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        for _ in range(20):
            temporary_name = f".{basename}.tmp-{secrets.token_hex(12)}"
            try:
                descriptor = os.open(temporary_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
                break
            except FileExistsError:
                continue
        if descriptor is None or temporary_name is None:
            raise IndexError(f"unable to allocate temporary output: {path}")
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = None
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, basename, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        temporary_name = None
    except (OSError, ValueError) as exc:
        raise IndexError(f"output write failed: {path}") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if temporary_name is not None:
            try:
                if parent_fd is not None:
                    os.unlink(temporary_name, dir_fd=parent_fd)
            except OSError:
                pass
        if parent_fd is not None:
            os.close(parent_fd)


def check_target(path: Path, expected: bytes) -> int:
    try:
        _validate_output_path(path)
        actual = path.read_bytes()
    except (IndexError, OSError) as exc:
        print(f"review_bundle_index_html_check=unreadable target={path} error={exc}", file=sys.stderr)
        return 1
    if actual != expected:
        print(f"review_bundle_index_html_check=stale target={path}", file=sys.stderr)
        return 1
    print(f"review_bundle_index_html_check=ok target={path}")
    return 0


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--output", type=Path)
    group.add_argument("--check", type=Path)
    return parser.parse_args(None if argv is None else list(argv))


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    output = args.output or args.check or OUTPUT_PATH
    try:
        rendered = render_html(ROOT, output).encode("utf-8")
        if args.check:
            return check_target(args.check, rendered)
        if args.output:
            atomic_write(output, rendered)
            print(f"review_bundle_index_html=written target={output}")
            return 0
        sys.stdout.buffer.write(rendered)
        return 0
    except (IndexError, OSError, UnicodeError) as exc:
        print(f"review_bundle_index_html=failed error={exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
