#!/usr/bin/env python3
"""Record which commit of each site holds the approved shared files.

theme.css, app.js and mermaid-init.js must be the same files on OverKill Hill,
Glee-fully Tools and AskJamie. validate.yml compares one exact commit per site.
This script writes those commits everywhere they are named:

- a new dated record in docs/audit/
- the two places in .github/workflows/validate.yml
- the sentence in scripts/README.md that names the current record

By default it takes the latest origin/main of the three sibling checkouts, and
does nothing when the three files are still the ones in the current record. It
refuses a commit that is not on origin/main, and sites whose files differ. It
never commits. The owner approves a record by merging its pull request.

    python3 scripts/record-foundation-release.py            write a new record
    python3 scripts/record-foundation-release.py --check    only check that the named commits agree

Exit codes: 0 done, or nothing to record. 1 refused, or --check found a difference.
"""
from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ".github/workflows/validate.yml"
README = "scripts/README.md"
RECORDS = "docs/audit"
TITLES = {"overkill-hill": "OverKill Hill", "glee-fullytools": "Glee-fully Tools", "askjamie": "AskJamie"}
VARIABLES = {
    "overkill-hill": "THEME_CONTROL_OKH_REVISION",
    "glee-fullytools": "THEME_CONTROL_GLEE_REVISION",
    "askjamie": "THEME_CONTROL_ASKJAMIE_REVISION",
}
POINTER_RE = re.compile(r"(The current release record\s+is `docs/audit/)(foundation-release-[\w-]+\.md)(`)")

spec = importlib.util.spec_from_file_location("sync_foundation_files", Path(__file__).with_name("sync-foundation-files.py"))
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class RecordError(Exception):
    """A reason to stop that the person running this can act on."""


def read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def pin_patterns(name: str) -> list[re.Pattern]:
    """Where validate.yml names one site's commit: the job variable and the test's site list."""
    label = sync.SITE_LABELS[name]
    return [
        re.compile(rf"(^\s*{VARIABLES[name]}:\s*)([0-9a-f]{{40}})(?=\s*$)", re.MULTILINE),
        re.compile(rf'(\{{"name":"{label}",[^}}]*"revision":")([0-9a-f]{{40}})(?=")'),
    ]


def workflow_pins(text: str) -> dict[str, str]:
    pins = {}
    for name in sync.REPO_DIRS:
        found = []
        for pattern in pin_patterns(name):
            matches = pattern.findall(text)
            if len(matches) != 1:
                raise RecordError(f"{WORKFLOW} should name the {TITLES[name]} commit once as a variable and once in "
                                  "THEME_CONTROL_SITES")
            found.append(matches[0][1])
        if found[0] != found[1]:
            raise RecordError(f"{WORKFLOW} names two different {TITLES[name]} commits: {found[0][:7]} and {found[1][:7]}")
        pins[name] = found[0]
    return pins


def current_record(root: Path) -> tuple[Path, dict[str, str]]:
    """The record that scripts/README.md calls current, and the commits it names."""
    matches = POINTER_RE.findall(read(root / README))
    if len(matches) != 1:
        raise RecordError(f"{README} should name the current release record once")
    path = root / RECORDS / matches[0][1]
    if not path.exists():
        raise RecordError(f"{README} names {RECORDS}/{path.name}, which does not exist")
    record = sync.load_release_record(path)
    pins = record["site_revisions"]
    if record["source"] != {"repository": "overkill-hill", "revision": pins["overkill-hill"]}:
        raise RecordError(f"{path.name} names one OverKill Hill commit as the source and another as the site")
    return path, pins


def check(root: Path) -> tuple[Path, dict[str, str]]:
    path, recorded = current_record(root)
    pinned = workflow_pins(read(root / WORKFLOW))
    for name in sync.REPO_DIRS:
        if recorded[name] != pinned[name]:
            raise RecordError(f"{path.name} names {TITLES[name]} {recorded[name][:7]}, but {WORKFLOW} names "
                              f"{pinned[name][:7]}")
    return path, pinned


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, timeout=120)


def latest(name: str, repo: Path, fetch: bool) -> str:
    if not repo.is_dir():
        raise RecordError(f"no {TITLES[name]} checkout at {repo}. Name it with --repo-path {name}=PATH")
    if fetch:
        result = git(repo, "fetch", "--quiet", "origin", "main")
        if result.returncode:
            raise RecordError(f"could not fetch {TITLES[name]}: {result.stderr.strip()}")
    result = git(repo, "rev-parse", "--verify", "origin/main^{commit}")
    if result.returncode:
        raise RecordError(f"the {TITLES[name]} checkout at {repo} has no origin/main")
    return result.stdout.strip()


def fingerprints(repos: dict[str, Path], pins: dict[str, str]) -> list[dict]:
    """The three files at these commits. Stops when a site's copy differs from OverKill Hill's."""
    report, problems = sync.verify_revisions(sync.FOUNDATION_FILES, repos, "overkill-hill", pins["overkill-hill"], pins)
    if problems:
        raise RecordError("the sites do not hold the same shared files. Sync them first.\n  " + "\n  ".join(problems))
    return [{"asset": row["asset"], **row["expected"]} for row in report["fingerprints"]]


def render(date: str, previous: Path, old: dict[str, str], new: dict[str, str], files: list[dict]) -> str:
    record = {
        "schema": sync.RELEASE_RECORD_SCHEMA,
        "source": {"repository": "overkill-hill", "revision": new["overkill-hill"]},
        "site_revisions": {name: new[name] for name in sync.REPO_DIRS},
    }
    sites = "\n".join(f"| {TITLES[name]} | `{old[name][:7]}` | `{new[name][:7]}` |" for name in sync.REPO_DIRS)
    rows = "\n".join(f"| `{row['asset']}` | `{row['sha256']}` | {row['bytes']} |" for row in files)
    previous_date = previous.stem.removeprefix("foundation-release-")
    return f"""# Shared foundation release: {date}

`theme.css`, `app.js` and `mermaid-init.js` are the same files on OverKill Hill, Glee-fully Tools and AskJamie.
This record names the exact commits that `validate.yml` compares. It replaces
[the {previous_date} record]({previous.name}) as the current one, and that file stays as history.

**Approval:** the owner approves these versions by merging the pull request that adds this record.

```json
{json.dumps(record, indent=2)}
```

## Where each version comes from

Every new pin was on the site's `main` when this record was written.

| Site | Previous pin | New pin |
| --- | --- | --- |
{sites}

## File fingerprints

| File | SHA-256 | Bytes |
| --- | --- | ---: |
{rows}

## Checked

`scripts/record-foundation-release.py` found the three files identical at these commits and wrote this record.
CI compares them again and runs the color-scheme control tests on the same commits. That does not cover every page,
other browsers or screen reader output.
"""


def release(root: Path, repos: dict[str, Path], chosen: dict[str, str], date: str, fetch: bool) -> Path | None:
    """Write the record and every place that names it. Returns None when nothing changed."""
    previous, old = check(root)
    main = {name: latest(name, repos[name], fetch) for name in sync.REPO_DIRS}
    new = dict(main)
    for name, revision in chosen.items():
        new[name], error = sync.resolve_revision(repos[name], revision)
        if error:
            raise RecordError(f"{TITLES[name]} {revision}: {error}")
        if git(repos[name], "merge-base", "--is-ancestor", revision, "origin/main").returncode:
            raise RecordError(f"{TITLES[name]} {revision[:7]} is not on origin/main")
    files = fingerprints(repos, new)
    # Commits that only change other files need no new record, unless someone names them.
    if new == old or (not chosen and files_match_record(previous, files)):
        return None
    if workflow_pins(git(root, "show", f"origin/main:{WORKFLOW}").stdout) != old:
        raise RecordError("this checkout and its origin/main name different commits. Bring it up to date, or finish the "
                          "record that is already under way")

    target = root / RECORDS / f"foundation-release-{date}.md"
    number = 2
    while target.exists():
        target = root / RECORDS / f"foundation-release-{date}-{number}.md"
        number += 1
    before = {root / path: (root / path).read_bytes() for path in (WORKFLOW, README)}
    workflow = read(root / WORKFLOW)
    for name in sync.REPO_DIRS:
        for pattern in pin_patterns(name):
            workflow = pattern.sub(lambda match, sha=new[name]: match[1] + sha, workflow)
    readme = POINTER_RE.sub(lambda match: match[1] + target.name + match[3], read(root / README))
    text = render(target.stem.removeprefix("foundation-release-"), previous, old, new, files)
    try:
        target.write_bytes(text.encode("utf-8"))
        (root / WORKFLOW).write_bytes(workflow.encode("utf-8"))
        (root / README).write_bytes(readme.encode("utf-8"))
        check(root)
    except BaseException:
        target.unlink(missing_ok=True)
        for path, content in before.items():
            path.write_bytes(content)
        raise
    return target


def files_match_record(record: Path, files: list[dict]) -> bool:
    text = read(record)
    return all(f"| `{row['asset']}` | `{row['sha256']}` |" in text for row in files)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="check that the named commits agree, and write nothing")
    parser.add_argument("--site-revision", action="append", default=[], metavar="NAME=SHA",
                        help="use this full commit SHA instead of the latest origin/main")
    parser.add_argument("--repo-path", action="append", default=[], metavar="NAME=PATH", help="where a site is checked out")
    parser.add_argument("--no-fetch", action="store_true", help="use origin/main as it was last fetched")
    args = parser.parse_args()
    try:
        if args.check:
            path, _ = check(ROOT)
            print(f"{path.name} and {WORKFLOW} name the same commits.")
            return 0
        chosen = dict(sync.parse_named_value(value, "--site-revision") for value in args.site_revision)
        repos = {**sync.discover_repos(ROOT.parent), "overkill-hill": ROOT}
        for value in args.repo_path:
            name, path = sync.parse_named_value(value, "--repo-path")
            repos[name] = Path(path).resolve()
        target = release(ROOT, repos, chosen, datetime.date.today().isoformat(), not args.no_fetch)
    except (RecordError, ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    if target is None:
        print("Nothing to record. The shared files are the ones in the current record.")
    else:
        print(f"Wrote {target.relative_to(ROOT)} and updated {WORKFLOW} and {README}.\n"
              "Add a changelog entry, then open a pull request. Merging it is the owner's approval.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
