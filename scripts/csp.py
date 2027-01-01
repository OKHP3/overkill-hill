#!/usr/bin/env python3
"""Canonical CSP policies and page classification for the static site."""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from public_page_boundary import is_public_page_path

ROOT = Path(__file__).resolve().parents[1]
POLICY_FILE = ROOT / "config" / "csp-policies.json"
MURDERBIRD_THEME_AUDIO = "https://okhp3.github.io/murderbird-uncaged/audio/iron-verdict-v3/full-song.mp3"
CSP_HEADER = "Content-Security-Policy"
CSP_REPORT_ONLY_HEADER = f"{CSP_HEADER}-Report-Only"


class CspPageManifestError(ValueError):
    """Raised when a CSP source-manifest page declaration cannot be used."""


class CspPageInventoryError(RuntimeError):
    """Raised when tracked HTML pages cannot be discovered from Git."""


class CspPageReadError(RuntimeError):
    """Raised when a discovered CSP page cannot be read."""

    def __init__(self, path: Path, cause: OSError) -> None:
        self.path = path
        self.cause = cause
        super().__init__(f"{path}: could not read CSP page: {cause}")


META_RE = re.compile(
    rf'<meta\s+http-equiv=["\']{re.escape(CSP_HEADER)}["\']\s+content=(["\'])(.*?)\1\s*/?>',
    re.IGNORECASE,
)

SCRIPT_TYPE_RE = re.compile(r"""\stype\s*=\s*(["\']?)([^"\'\s>]*)\1""", re.IGNORECASE)


def page_class(path: Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    if rel in {"404.html", "under-construction.html", "search/index.html", "vault/index.html"}:
        return "utility"
    if rel in {"writings/murderbird/index.html", "projects/murderbird-uncaged/index.html"}:
        return "murderbird"
    source = read_page_source(path)
    # Pages that host another application need an explicit frame destination.
    is_embed = 'id="tool-iframe"' in source or 'id="skillz-iframe"' in source or "<iframe" in source
    # Mermaid renders its own inline styles and <style> blocks at runtime, per
    # diagram, per page load. A build-time hash allowlist can never cover
    # that, so pages with a live diagram get a scoped style-src relaxation
    # instead of silently losing their theme styling under a hash-only
    # policy. script-src is unaffected -- these pages stay just as
    # hash-locked for scripts as every other page. The two conditions are
    # independent (projects/found-ry hosts both an iframe and a diagram),
    # so a page can need both allowances at once.
    is_diagram = _renders_live_mermaid(source)
    if is_embed and is_diagram:
        return "embed-diagram"
    if is_embed:
        return "embed"
    if is_diagram:
        return "diagram"
    return "standard"


def _renders_live_mermaid(source: str) -> bool:
    return bool(re.search(r"""class=["\'][^"\']*\bmermaid\b""", source, re.IGNORECASE))


def read_page_source(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise CspPageReadError(path, exc) from exc


def sha256_source(value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).digest()
    return "'sha256-" + base64.b64encode(digest).decode("ascii") + "'"


def is_json_ld(attributes: str) -> bool:
    """Use the first type attribute, as a browser does when one is repeated."""
    declared = SCRIPT_TYPE_RE.search(attributes)
    return bool(declared) and declared.group(2).lower() == "application/ld+json"


def inline_script_hashes(source: str) -> set[str]:
    """Hash every inline script a browser would run.

    JSON-LD is skipped. Browsers treat it as data and never run it, so CSP does
    not apply to it, and hashing it rewrote the policy on every page whenever
    one article's structured data changed. Any other type is still hashed.
    """
    return {
        sha256_source(match.group(2))
        for match in re.finditer(r"<script\b(?![^>]*\bsrc=)([^>]*)>([\s\S]*?)</script>", source, re.I)
        if match.group(2).strip() and not is_json_ld(match.group(1))
    }


def inline_sources(path: Path) -> tuple[set[str], set[str]]:
    source = read_page_source(path)
    script_hashes = inline_script_hashes(source)
    style_attr_hashes = {
        sha256_source(html.unescape(match.group(2)))
        for match in re.finditer(r'\bstyle=(["\'])(.*?)\1', source, re.I)
    }
    return script_hashes, style_attr_hashes


def all_pages() -> list[Path]:
    """Return published pages plus manifest-declared generated routes.

    The manifest is a deliberate CSP-specific addition to the shared public
    page boundary: a generated route must receive a CSP before it is tracked
    by git, so the manifest is required rather than an optional fallback.
    Every tracked and manifest candidate still passes
    ``is_public_page_path`` so source templates, fixtures, and translation
    evidence cannot become CSP pages by accident.
    """
    try:
        tracked = subprocess.run(
            ["git", "ls-files", "*.html"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = (getattr(exc, "stderr", None) or str(exc)).strip()
        raise CspPageInventoryError(
            "CSP page inventory requires a Git worktree to discover tracked HTML pages. "
            "Run the release validator from the repository checkout with its .git metadata; "
            f"Git reported: {detail}"
        ) from exc
    # Newly built routes must participate before git add, so local validation
    # and a fresh CI checkout compute the same policy inventory.
    names = set(tracked.stdout.splitlines())
    manifest = ROOT / "site-src" / "pages.json"
    manifest_name = manifest.relative_to(ROOT).as_posix()
    if not manifest.is_file():
        raise CspPageManifestError(
            f"{manifest_name}: required CSP source page manifest is missing or not a regular file. "
            "Restore site-src/pages.json or regenerate the source page inventory "
            "before running CSP generation."
        )
    if manifest.is_file():
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise CspPageManifestError(
                f"{manifest_name}: cannot read CSP source page manifest: {exc}"
            ) from exc
        pages = payload.get("pages") if isinstance(payload, dict) else None
        if not isinstance(pages, list):
            raise CspPageManifestError(
                f'{manifest_name}: expected a top-level "pages" array'
            )
        if not pages:
            raise CspPageManifestError(
                f'{manifest_name}: "pages" must not be empty. Regenerate the source page '
                "inventory so generated, untracked routes are included before running CSP "
                "generation."
            )

        root = ROOT.resolve()
        errors: list[str] = []
        public_routes: dict[str, int] = {}
        for index, page in enumerate(pages, start=1):
            if not isinstance(page, dict):
                errors.append(
                    f'{manifest_name}: page entry {index} path <unavailable> must be '
                    'an object with a "path"'
                )
                continue
            raw_path = page.get("path")
            if not isinstance(raw_path, str) or not raw_path:
                display_path = repr(raw_path) if raw_path is not None else "<missing>"
                errors.append(
                    f'{manifest_name}: page entry {index} path {display_path} must contain '
                    'a non-empty string "path"'
                )
                continue
            if (
                raw_path.startswith("/")
                or re.match(r"^[A-Za-z]:", raw_path)
                or ".." in raw_path.split("/")
            ):
                errors.append(
                    f"{manifest_name}: page entry {index} path {raw_path!r} is outside or "
                    "could escape the repository root; use a contained relative path"
                )
                continue
            if (
                raw_path != raw_path.strip()
                or "\\" in raw_path
                or "?" in raw_path
                or "#" in raw_path
                or not raw_path.endswith(".html")
                or any(part in {"", "."} for part in raw_path.split("/"))
            ):
                errors.append(
                    f'{manifest_name}: page entry {index} path {raw_path!r} must be a '
                    "normalized repository-relative .html path without query or fragment"
                )
                continue

            candidate = root / raw_path
            try:
                resolved = candidate.resolve()
            except (OSError, RuntimeError, ValueError) as exc:
                errors.append(
                    f"{manifest_name}: page entry {index} path {raw_path!r} "
                    f"cannot be resolved: {exc}"
                )
                continue
            try:
                resolved.relative_to(root)
            except ValueError:
                errors.append(
                    f"{manifest_name}: page entry {index} path {raw_path!r} "
                    "resolves outside the repository root; use a contained relative path"
                )
                continue
            if not candidate.is_file():
                errors.append(
                    f"{manifest_name}: page entry {index} path {raw_path!r} does not exist "
                    "as a regular HTML file; generate the page or correct/remove the stale "
                    "manifest entry"
                )
                continue
            # Validate declared evidence paths too, then deliberately leave
            # them out of the CSP inventory through the shared boundary.
            if is_public_page_path(candidate, root):
                public_path = candidate.relative_to(root).as_posix()
                first_entry = public_routes.get(public_path)
                if first_entry is not None:
                    errors.append(
                        f"{manifest_name}: duplicate public route {public_path!r} "
                        f"in page entries {first_entry} and {index}"
                    )
                else:
                    public_routes[public_path] = index
                names.add(public_path)
        if errors:
            raise CspPageManifestError("\n".join(errors))
    return sorted(
        ROOT / name
        for name in names
        if is_public_page_path(ROOT / name, ROOT)
    )


def build_policies() -> dict[str, str]:
    classes = ("standard", "embed", "utility", "diagram", "embed-diagram", "murderbird")
    hashes: dict[str, set[str]] = {kind: set() for kind in classes}
    style_hashes: dict[str, set[str]] = {kind: set() for kind in classes}
    for page in all_pages():
        scripts, styles = inline_sources(page)
        kind = page_class(page)
        # Preserve the existing standard script allowlist when separating the story policy.
        if kind == "murderbird":
            hashes["standard"].update(scripts)
        hashes[kind].update(scripts)
        style_hashes[kind].update(styles)

    common = (
        "default-src 'self'; "
        "script-src 'self' https://www.googletagmanager.com "
        + " ".join(sorted(hashes["standard"]))
        + "; script-src-attr 'none'; "
        "style-src 'self' "
        + " ".join(sorted(style_hashes["standard"]))
        + "; style-src-attr 'unsafe-hashes' "
        + " ".join(sorted(style_hashes["standard"]))
        + "; font-src 'self' data:; "
        "img-src 'self' data: https://overkillhill.com https://*.github.io https://avatars.githubusercontent.com https://www.googletagmanager.com; "
        "connect-src 'self' https://www.google-analytics.com https://*.google-analytics.com https://www.googletagmanager.com https://okhp3.github.io; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; "
        "manifest-src 'self'; upgrade-insecure-requests"
    )

    # Keep each class explicit even where it currently shares most directives.
    # This prevents an embed allowance from silently spreading to ordinary pages.
    #
    # "diagram_style" is a scoped style-src/style-src-attr relaxation for
    # page classes that render a live Mermaid diagram: Mermaid generates its
    # inline styles and <style> blocks at render time in the browser, so a
    # build-time hash allowlist can never cover them. Hashes and
    # 'unsafe-inline' must not appear together in the same directive --
    # CSP ignores 'unsafe-inline' whenever a hash-source is present -- so
    # the style hashes are omitted entirely for these classes rather than
    # added alongside it. script-src is identical in rigor across every
    # class regardless of diagram_style.
    policies = {"standard": common}
    class_config = (
        ("embed", "https://okhp3.github.io", False),
        ("utility", "", False),
        ("diagram", "", True),
        ("embed-diagram", "https://okhp3.github.io", True),
        ("murderbird", "", False),
    )
    for kind, frame, diagram_style in class_config:
        if diagram_style:
            style_directives = (
                "style-src 'self' 'unsafe-inline'; "
                "style-src-attr 'unsafe-inline'; "
            )
        else:
            style_directives = (
                "style-src 'self' "
                + " ".join(sorted(style_hashes[kind]))
                + "; style-src-attr 'unsafe-hashes' "
                + " ".join(sorted(style_hashes[kind]))
                + "; "
            )
        policy = (
            "default-src 'self'; "
            "script-src 'self' https://www.googletagmanager.com "
            + " ".join(sorted(hashes[kind]))
            + "; script-src-attr 'none'; "
            + style_directives
            + "font-src 'self' data:; "
            "img-src 'self' data: https://overkillhill.com https://*.github.io https://avatars.githubusercontent.com https://www.googletagmanager.com; "
            "connect-src 'self' https://www.google-analytics.com https://*.google-analytics.com https://www.googletagmanager.com https://okhp3.github.io; "
            + (f"media-src 'self' {MURDERBIRD_THEME_AUDIO}; " if kind == "murderbird" else "")
            + (f"frame-src 'self' {frame}; " if frame else "")
            + "object-src 'none'; base-uri 'self'; form-action 'self'; "
            "manifest-src 'self'; upgrade-insecure-requests"
        )
        policies[kind] = policy
    return policies


def build_edge_policy() -> str:
    """Build the enforcing header policy, broad enough for every page class.

    Page meta policies remain the tighter class-specific policies. Browsers
    intersect the header and meta policies, so this header must permit the
    union while never adding a destination absent from the page policies.
    """
    scripts: set[str] = set()
    styles: set[str] = set()
    for page in all_pages():
        page_scripts, page_styles = inline_sources(page)
        scripts.update(page_scripts)
        styles.update(page_styles)
    # style-src stays 'unsafe-inline' here rather than hash-only: this
    # envelope has to be broad enough to cover the "diagram" and
    # "embed-diagram" page classes too (see build_policies), and a
    # hash-source alongside 'unsafe-inline' in the same directive causes
    # browsers to ignore 'unsafe-inline' entirely. Per-page meta policies
    # remain the real, tighter enforcement for every other page; this
    # header is only ever meant to be a permissive outer bound (see the
    # module docstring above).
    return (
        "default-src 'self'; script-src 'self' https://www.googletagmanager.com "
        + " ".join(sorted(scripts))
        + "; script-src-attr 'none'; style-src 'self' 'unsafe-inline'; "
        "style-src-attr 'unsafe-inline'; "
        "font-src 'self' data:; "
        "img-src 'self' data: https://overkillhill.com https://*.github.io https://avatars.githubusercontent.com https://www.googletagmanager.com; "
        "connect-src 'self' https://www.google-analytics.com https://*.google-analytics.com "
        "https://www.googletagmanager.com https://okhp3.github.io; "
        f"media-src 'self' {MURDERBIRD_THEME_AUDIO}; "
        "frame-src 'self' https://okhp3.github.io; frame-ancestors 'self'; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; manifest-src 'self'; "
        "upgrade-insecure-requests; report-uri /__csp-report"
    )


def load_policies() -> dict[str, str]:
    return json.loads(POLICY_FILE.read_text(encoding="utf-8"))["policies"]


def meta_policy(path: Path) -> str | None:
    source = path.read_text(encoding="utf-8", errors="replace")
    match = META_RE.search(source)
    return match.group(2) if match else None


def render_meta(policy: str) -> str:
    return f'<meta http-equiv="Content-Security-Policy" content="{policy}" />'
