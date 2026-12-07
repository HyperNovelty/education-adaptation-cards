#!/usr/bin/env python3
"""Audit the explicit public-domain review bundle without discovering files."""
from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import re
import secrets
import stat
import sys
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import Iterable, Sequence
from urllib.parse import urlsplit

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_review_bundle_manifest as manifest_builder
from scripts import render_review_bundle_index_html as index_renderer

ROOT = manifest_builder.ROOT
MANIFEST_PATH = manifest_builder.MANIFEST_PATH
INDEX_PATH = index_renderer.INDEX_PATH
AUDIT_BOUNDARY = (
    "This audit checks explicit file integrity, offline navigation, and passive index content only. "
    "It does not establish evidence truth, educational quality, grading, learner readiness, approval, "
    "or deployment permission."
)


class AuditError(Exception):
    """A fail-closed audit error."""


def _relative_path(value: object, label: str) -> PurePosixPath:
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise AuditError(f"unsafe {label}: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise AuditError(f"unsafe {label}: {value!r}")
    return path


def _require_secure_io() -> None:
    if not (os.name == "posix" and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW")):
        raise AuditError("secure descriptor-relative I/O unsupported on this platform")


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


def _open_root(root: Path) -> tuple[Path, int]:
    absolute = Path(os.path.abspath(root))
    try:
        return absolute, _open_absolute_directory(absolute)
    except OSError as exc:
        raise AuditError(f"unreadable bundle root: {root}") from exc


def _open_parent(root_fd: int, parts: Sequence[str]) -> int:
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


def _read_member(root_fd: int, relative: str, label: str) -> bytes:
    parts = _relative_path(relative, label).parts
    descriptor = None
    try:
        parent_fd = _open_parent(root_fd, parts[:-1])
        try:
            descriptor = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise AuditError(f"{label} is not a regular non-symlink file: {relative}")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = None
            return stream.read()
    except AuditError:
        raise
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AuditError(f"symlink {label}: {relative}") from exc
        raise AuditError(f"missing or unreadable {label}: {relative}") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _read_absolute_file(path: Path, label: str) -> bytes:
    """Read a standalone file with the same no-follow descriptor guarantees."""
    absolute = Path(os.path.abspath(path))
    parent_fd = descriptor = None
    try:
        parent_fd = _open_absolute_directory(absolute.parent)
        descriptor = os.open(absolute.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise AuditError(f"{label} is not a regular non-symlink file: {path}")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = None
            return stream.read()
    except AuditError:
        raise
    except OSError as exc:
        raise AuditError(f"missing or unreadable {label}: {path}") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if parent_fd is not None:
            os.close(parent_fd)


def _relative_to_root(path: Path, root: Path, label: str) -> str:
    try:
        return path.absolute().relative_to(root).as_posix()
    except ValueError as exc:
        raise AuditError(f"{label} is outside bundle root: {path}") from exc


class _PassiveIndexParser(HTMLParser):
    ACTIVE_TAGS = {
        "script", "form", "iframe", "object", "embed", "applet", "base",
        "button", "input", "select", "textarea", "video", "audio", "source",
        "img", "link", "track", "svg", "math", "image", "use", "foreignobject",
    }
    URL_ATTRS = {"href", "src", "action", "formaction", "poster", "cite", "data"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.errors: list[str] = []

    def _attrs(self, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            lowered = name.lower()
            if ":" in lowered:
                self.errors.append(f"namespaced attribute: {name}")
            if lowered.startswith("on"):
                self.errors.append(f"event handler attribute: {name}")
            if lowered == "style" and value and re.search(r"(?:https?://|//|(?:javascript|data):)", value, re.IGNORECASE):
                self.errors.append(f"external or unsafe style URL: {value}")
            if lowered in self.URL_ATTRS and value is not None:
                parts = urlsplit(value)
                if parts.scheme or parts.netloc or value.startswith("//"):
                    self.errors.append(f"external or unsafe URL: {value}")
            if lowered == "http-equiv" and value and value.lower() == "refresh":
                self.errors.append("meta refresh")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lowered = tag.lower()
        if ":" in lowered:
            self.errors.append(f"namespaced tag: {tag}")
        if lowered in self.ACTIVE_TAGS:
            self.errors.append(f"active tag: {tag}")
        self._attrs(attrs)
        if lowered == "a":
            href = dict((name.lower(), value) for name, value in attrs).get("href")
            if href is None:
                self.errors.append("anchor without href")
            else:
                self.links.append(href)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_data(self, data: str) -> None:
        if re.search(r"(?:https?://|//|(?:javascript|data):)", data, re.IGNORECASE):
            self.errors.append(f"external or unsafe URL text: {data}")


def _manifest_members(manifest: object, root_fd: int) -> tuple[str, ...]:
    if not isinstance(manifest, dict) or manifest.get("report_type") != "education_adaptation_cards.review_bundle_manifest":
        raise AuditError("malformed manifest report")
    files = manifest.get("files")
    if not isinstance(files, list):
        raise AuditError("malformed manifest files")
    expected = tuple(path for path, _ in manifest_builder.INVENTORY)
    seen: set[str] = set()
    for entry in files:
        if not isinstance(entry, dict):
            raise AuditError("malformed manifest entry")
        path = entry.get("path")
        normalized = _relative_path(path, "manifest path").as_posix()
        if normalized in seen:
            raise AuditError(f"duplicate manifest path: {normalized}")
        seen.add(normalized)
        if normalized == MANIFEST_PATH or normalized not in expected:
            raise AuditError(f"unexpected manifest path: {normalized}")
        expected_kind = dict(manifest_builder.INVENTORY)[normalized]
        if entry.get("kind") != expected_kind:
            raise AuditError(f"unexpected manifest kind: {normalized}")
        if not isinstance(entry.get("bytes"), int) or entry["bytes"] < 0:
            raise AuditError(f"invalid declared bytes: {normalized}")
        if not isinstance(entry.get("sha256"), str) or len(entry["sha256"]) != 64 or any(c not in "0123456789abcdef" for c in entry["sha256"]):
            raise AuditError(f"invalid lowercase SHA-256: {normalized}")
        data = _read_member(root_fd, normalized, "manifest member")
        if len(data) != entry["bytes"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise AuditError(f"manifest identity mismatch: {normalized}")
    if seen != set(expected) or len(seen) != len(expected):
        raise AuditError("manifest inventory does not exactly match the explicit bundle inventory")
    return expected


def _index_links(index_bytes: bytes, index_path: str, root: Path, root_fd: int) -> tuple[str, ...]:
    try:
        html = index_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AuditError("index is not UTF-8") from exc
    parser = _PassiveIndexParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:
        raise AuditError("malformed index HTML") from exc
    if parser.errors:
        raise AuditError("index passive-content violation: " + parser.errors[0])
    expected = tuple(path for path, _, _ in index_renderer.INVENTORY)
    links: list[str] = []
    seen: set[str] = set()
    for href in parser.links:
        if not isinstance(href, str) or not href or "\x00" in href or "\\" in href:
            raise AuditError(f"unsafe index link: {href!r}")
        parts = urlsplit(href)
        if parts.scheme or parts.netloc or href.startswith("//") or parts.query or parts.fragment:
            raise AuditError(f"external or unsafe index link: {href!r}")
        candidate = Path(os.path.normpath(root / Path(index_path).parent / Path(*PurePosixPath(href).parts)))
        try:
            relative = candidate.relative_to(root).as_posix()
        except ValueError as exc:
            raise AuditError(f"index link escapes bundle root: {href!r}") from exc
        if relative in seen:
            raise AuditError(f"duplicate index link: {relative}")
        seen.add(relative)
        _read_member(root_fd, relative, "index target")
        links.append(relative)
    if tuple(sorted(links)) != tuple(sorted(expected)):
        raise AuditError("index links do not exactly cover the explicit bundle surfaces")
    return tuple(links)


def audit_bundle(manifest_path: Path, index_path: Path, bundle_root: Path = ROOT) -> dict[str, object]:
    root, root_fd = _open_root(bundle_root)
    try:
        manifest_relative = _relative_to_root(manifest_path, root, "manifest")
        index_relative = _relative_to_root(index_path, root, "index")
        manifest_bytes = _read_member(root_fd, manifest_relative, "manifest")
        try:
            manifest = json.loads(manifest_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AuditError("malformed manifest JSON") from exc
        members = _manifest_members(manifest, root_fd)
        index_bytes = _read_member(root_fd, index_relative, "index")
        links = _index_links(index_bytes, index_relative, root, root_fd)
        if INDEX_PATH not in members or MANIFEST_PATH not in links:
            raise AuditError("manifest and index must cross-reference their explicit surfaces")
        if (set(members) - {INDEX_PATH}) != (set(links) - {MANIFEST_PATH}):
            raise AuditError("manifest and index explicit surfaces do not match")
        return {
            "report_type": "education_adaptation_cards.review_bundle_audit",
            "report_version": 1,
            "decision": "pass",
            "boundary": AUDIT_BOUNDARY,
            "checks": {
                "manifest_identity": {"status": "pass", "member_count": len(members)},
                "index_link_coverage": {"status": "pass", "link_count": len(links)},
                "index_passive_content": {"status": "pass"},
            },
            "explicit_surfaces": list(members),
            "audit_report_excluded_from_manifest_and_index": True,
            "exclusion_reason": "The maintainer-side decision surface is excluded to avoid circular hashing and inventory broadening.",
        }
    finally:
        os.close(root_fd)


def render_json(report: dict[str, object]) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2) + "\n"


def _atomic_write(target: Path, rendered: str) -> None:
    parent = target.absolute().parent
    parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    temporary: str | None = None
    try:
        info = os.lstat(target)
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise AuditError(f"unsafe output target: {target}")
    except FileNotFoundError:
        pass
    try:
        for _ in range(20):
            temporary = f".{target.name}.tmp-{secrets.token_hex(12)}"
            try:
                fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
                break
            except FileExistsError:
                continue
        else:
            raise AuditError("unable to allocate temporary output")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target.name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        temporary = None
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary, dir_fd=parent_fd)
            except OSError:
                pass
        os.close(parent_fd)


def _check(target: Path, rendered: str) -> int:
    try:
        actual = _read_absolute_file(target, "audit output")
    except AuditError:
        print(f"review_bundle_audit_check=unreadable target={target}", file=sys.stderr)
        return 1
    if actual != rendered.encode("utf-8"):
        print(f"review_bundle_audit_check=stale target={target}", file=sys.stderr)
        return 1
    print(f"review_bundle_audit_check=ok target={target}")
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--output", type=Path)
    group.add_argument("--check", type=Path)
    parser.add_argument("--bundle-root", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=ROOT / MANIFEST_PATH)
    parser.add_argument("--index", type=Path, default=ROOT / INDEX_PATH)
    args = parser.parse_args(None if argv is None else list(argv))
    try:
        report = audit_bundle(args.manifest, args.index, args.bundle_root)
        rendered = render_json(report)
        if args.check:
            return _check(args.check, rendered)
        if args.output:
            _atomic_write(args.output, rendered)
            print(f"review_bundle_audit=written target={args.output}")
        else:
            print(rendered, end="")
        return 0
    except (AuditError, OSError) as exc:
        print(f"review_bundle_audit=failed error={exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
