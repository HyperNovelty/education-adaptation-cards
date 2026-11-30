#!/usr/bin/env python3
"""Build or check the deterministic public-domain review-bundle manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import stat
import sys
from pathlib import Path, PurePosixPath
from typing import Iterable, Sequence

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = "examples/rendered/public_domain_review_bundle_manifest.json"
BOUNDARY = (
    "File integrity is not evidence truth, educational quality, learner readiness, "
    "approval, grading, or deployment permission."
)
INVENTORY: tuple[tuple[str, str], ...] = (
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


class ManifestError(Exception):
    """A fail-closed manifest preflight error."""


def _validate_relative_path(path_text: str) -> PurePosixPath:
    if not isinstance(path_text, str) or not path_text or "\x00" in path_text or "\\" in path_text:
        raise ManifestError(f"unsafe path: {path_text!r}")
    path = PurePosixPath(path_text)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ManifestError(f"unsafe path: {path_text!r}")
    return path


def _safe_posix() -> bool:
    return (
        os.name == "posix"
        and hasattr(os, "O_DIRECTORY")
        and hasattr(os, "O_NOFOLLOW")
        and os.open in os.supports_dir_fd
        and os.stat in os.supports_dir_fd
        and os.unlink in os.supports_dir_fd
        and os.rename in os.supports_dir_fd
    )


def _require_secure_io() -> None:
    if not _safe_posix():
        raise ManifestError("secure descriptor-relative I/O unsupported on this platform")


def _open_absolute_directory(path: Path) -> int:
    """Open every absolute path component without following symlinks."""
    _require_secure_io()
    absolute = Path(os.path.abspath(path))
    current = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in absolute.parts[1:]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current)
            os.close(current)
            current = next_fd
        return current
    except Exception:
        os.close(current)
        raise


def _open_root(root: Path) -> int:
    return _open_absolute_directory(root)


def _open_root_parent(root_fd: int, parts: Sequence[str]) -> int:
    current = os.dup(root_fd)
    try:
        for part in parts:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current)
            os.close(current)
            current = next_fd
        return current
    except Exception:
        os.close(current)
        raise


def _read_member(relative_path: str, bundle_root: Path | None = None) -> bytes:
    path = _validate_relative_path(relative_path)
    root = Path(bundle_root or ROOT)
    root_fd = None
    descriptor = None
    try:
        root_fd = _open_root(root)
        parent_fd = _open_root_parent(root_fd, path.parts[:-1])
        try:
            descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ManifestError(f"directory/non-regular bundle member: {relative_path}")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = None
            return stream.read()
    except (OSError, ValueError) as exc:
        raise ManifestError(f"unreadable bundle member: {relative_path}") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if root_fd is not None:
            os.close(root_fd)


def build_manifest(inventory: Sequence[tuple[str, str]] = INVENTORY, bundle_root: Path | None = None) -> dict[str, object]:
    seen: set[str] = set()
    entries: list[dict[str, object]] = []
    for relative_path, kind in inventory:
        normalized = _validate_relative_path(relative_path).as_posix()
        if normalized in seen:
            raise ManifestError(f"duplicate bundle member: {normalized}")
        seen.add(normalized)
        if normalized == MANIFEST_PATH:
            raise ManifestError("manifest self-reference")
        data = _read_member(normalized, bundle_root)
        entries.append({"path": normalized, "kind": kind, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return {"report_type": "education_adaptation_cards.review_bundle_manifest", "report_version": 1, "boundary": BOUNDARY, "files": entries}


def render_json(manifest: dict[str, object]) -> str:
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def _open_output_parent(target: Path) -> tuple[int, str]:
    _require_secure_io()
    absolute = target.absolute()
    return _open_absolute_directory(absolute.parent), absolute.name


def _atomic_write(target: Path, rendered: str) -> None:
    parent_fd = None
    temporary_name: str | None = None
    try:
        parent_fd, basename = _open_output_parent(target)
        try:
            existing_info = os.stat(basename, dir_fd=parent_fd, follow_symlinks=False)
            if stat.S_ISLNK(existing_info.st_mode):
                raise ManifestError(f"symlink output target: {target}")
            if not stat.S_ISREG(existing_info.st_mode):
                raise ManifestError(f"non-regular output target: {target}")
            existing = os.open(basename, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
        except FileNotFoundError:
            existing = None
        if existing is not None:
            try:
                if not stat.S_ISREG(os.fstat(existing).st_mode):
                    raise ManifestError(f"non-regular output target: {target}")
            finally:
                os.close(existing)
        for _ in range(20):
            temporary_name = f".{basename}.tmp-{secrets.token_hex(12)}"
            try:
                descriptor = os.open(temporary_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
                break
            except FileExistsError:
                continue
        else:
            raise ManifestError(f"unable to allocate temporary output: {target}")
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as temporary:
            temporary.write(rendered)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, basename, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        temporary_name = None
    except (OSError, ValueError):
        if temporary_name is not None and parent_fd is not None:
            try:
                os.unlink(temporary_name, dir_fd=parent_fd)
            except OSError:
                pass
        raise
    finally:
        if parent_fd is not None:
            os.close(parent_fd)


def _check_target(target: Path, rendered: str) -> int:
    parent_fd = descriptor = None
    try:
        parent_fd, basename = _open_output_parent(target)
        descriptor = os.open(basename, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError("target is not a regular file")
        checked = b""
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            checked += chunk
    except FileNotFoundError:
        print(f"review_bundle_manifest_check=missing target={target}", file=sys.stderr)
        return 1
    except (OSError, ValueError, ManifestError):
        print(f"review_bundle_manifest_check=unreadable target={target}", file=sys.stderr)
        return 1
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if parent_fd is not None:
            os.close(parent_fd)
    try:
        json.loads(checked.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        print(f"review_bundle_manifest_check=invalid_json target={target}", file=sys.stderr)
        return 1
    if checked != rendered.encode("utf-8"):
        print(f"review_bundle_manifest_check=stale target={target}", file=sys.stderr)
        return 1
    print(f"review_bundle_manifest_check=ok target={target}")
    return 0


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--output", type=Path, help="Atomically write the manifest")
    group.add_argument("--check", type=Path, help="Compare exact bytes without writing")
    parser.add_argument("--bundle-root", type=Path, default=ROOT, help="Root from which inventory members are read")
    return parser.parse_args(None if argv is None else list(argv))


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        _require_secure_io()
        rendered = render_json(build_manifest(bundle_root=args.bundle_root))
        if args.check:
            return _check_target(args.check, rendered)
        if args.output:
            _atomic_write(args.output, rendered)
            print(f"review_bundle_manifest=written target={args.output}")
            return 0
        print(rendered, end="")
        return 0
    except (ManifestError, OSError) as exc:
        print(f"review_bundle_manifest=failed error={exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
