"""Exercise actual workflow group expressions across trigger/caller contexts.

This is a bounded expression fixture, not a GitHub scheduler simulation.
Live cancellation, deployment ordering, and retry acceptance remain CI checks.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
VALIDATE = (ROOT / '.github/workflows/validate.yml').read_text(encoding='utf-8')
PAGES = (ROOT / '.github/workflows/pages.yml').read_text(encoding='utf-8')
FOUNDATION_SITES = json.loads(
    (ROOT / 'config/theme-control-sites.json').read_text(encoding='utf-8')
)['sites']


def job(source, name):
    match = re.search(rf'^  {re.escape(name)}:\n(.*?)(?=^  [\w-]+:|\Z)', source, re.M | re.S)
    if not match:
        raise AssertionError(f'missing job {name}')
    return match[1]


def step(source, name):
    match = re.search(
        rf'^      - name: {re.escape(name)}\n(.*?)(?=^      - name:|\Z)',
        source,
        re.M | re.S,
    )
    if not match:
        raise AssertionError(f'missing step {name}')
    return match[1]


def artifact_upload_steps(source):
    return {
        match[1]: match[2]
        for match in re.finditer(
            r'^      - name: ([^\n]+)\n(.*?)(?=^      - name: |^  [\w-]+:\s*$|\Z)',
            source,
            re.M | re.S,
        )
        if re.search(r'(?m)^\s+uses: actions/upload-artifact@', match[2])
    }


def artifact_name(source, step_name, context):
    upload_step = step(source, step_name)
    match = re.search(r'(?m)^\s+name: (.+)$', upload_step)
    if not match:
        raise AssertionError(f'missing artifact name in step {step_name}')
    template = match[1]
    return re.sub(
        r'\$\{\{\s*github\.(run_id|run_attempt|sha)\s*\}\}',
        lambda found: context[found[1]],
        template,
    )


def group(source, context):
    template = re.search(r'^      group: (.+)$', source, re.M).group(1)

    def expression(match):
        text = match[1].strip()
        def atom(value):
            value = value.strip()
            if ' == ' in value:
                left, right = value.split(' == ', 1)
                return atom(left) == atom(right)
            if value.startswith('github.'):
                return context[value.removeprefix('github.')]
            if re.fullmatch("'[^']*'", value):
                return value[1:-1]
            raise AssertionError(f'unsupported fixture expression: {value}')
        for disjunction in text.split(' || '):
            result = True
            for conjunction in disjunction.split(' && '):
                result = result and atom(conjunction)
            if result:
                return str(result)
        return str(result)

    return re.sub(r'\$\{\{(.*?)\}\}', expression, template)


def context(
    workflow='Site Validation',
    event_name='push',
    ref='refs/heads/main',
    run_id='100',
    run_attempt='1',
    sha='abcdef1234567890',
):
    return locals()


def artifact_paths(upload_step):
    match = re.search(r'(?m)^(\s+)path:\s*(.*)$', upload_step)
    if not match:
        raise AssertionError('missing upload path')

    value = match[2].strip()
    if value != '|':
        return [value]

    indent = len(match[1])
    paths = []
    for line in upload_step[match.end():].splitlines():
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        if line.strip():
            paths.append(line.strip())
    return paths


def job_output(source, job_name, output_name):
    source_job = job(source, job_name)
    match = re.search(
        rf'(?m)^      {re.escape(output_name)}: (.+)$',
        source_job,
    )
    if not match:
        raise AssertionError(f'missing output {job_name}.{output_name}')
    return match[1]


def render_github_expressions(template, context):
    return re.sub(
        r'\$\{\{\s*github\.(run_id|run_attempt|sha)\s*\}\}',
        lambda found: context[found[1]],
        template,
    )


class ConcurrencyTests(unittest.TestCase):
    def test_theme_control_revision_summary_uses_each_configured_foundation_once(self):
        summary_step = step(job(VALIDATE, 'validate'), 'Record reviewed theme-control revisions')
        run_match = re.search(r'(?ms)^\s+run: \|\n(?P<run>.*)\Z', summary_step)
        self.assertIsNotNone(run_match, 'missing revision-summary run block')
        run = textwrap.dedent(run_match['run'])
        self.assertIn('config/theme-control-sites.json', run)
        self.assertIn('site["revisionVariable"]', run)
        self.assertIn('site["repository"]', run)

        contract_revision = '1' * 40
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_dir = root / 'config'
            config_dir.mkdir()
            (config_dir / 'theme-control-sites.json').write_text(
                json.dumps({'sites': FOUNDATION_SITES}),
                encoding='utf-8',
            )
            summary_path = root / 'github-step-summary.txt'
            environment = os.environ.copy()
            environment['THEME_CONTROL_CONTRACT_REVISION'] = contract_revision
            environment['GITHUB_STEP_SUMMARY'] = str(summary_path)
            revisions = {}
            for index, site in enumerate(FOUNDATION_SITES, start=1):
                revisions[site['revisionVariable']] = str(index) * 40
                environment[site['revisionVariable']] = revisions[site['revisionVariable']]

            result = subprocess.run(
                ['bash', '-c', 'set -euo pipefail\n' + run],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            summary = summary_path.read_text(encoding='utf-8')
            self.assertEqual(evidence, summary)
            self.assertEqual(
                len(re.findall(rf'(?m)^Contract\s+{contract_revision}\s+', evidence)),
                1,
                'the explicit contract revision must appear exactly once',
            )
            for site in FOUNDATION_SITES:
                with self.subTest(site=site['name']):
                    revision = revisions[site['revisionVariable']]
                    line = (
                        rf'(?m)^{re.escape(site["name"])}\s+{revision}\s+'
                        rf'\({re.escape(site["repository"])}; contract {contract_revision}\)$'
                    )
                    self.assertEqual(
                        len(re.findall(line, evidence)),
                        1,
                        f'{site["name"]} must appear exactly once in the summary',
                    )

    def test_all_validation_artifact_names_are_unique_and_keep_their_purpose_prefixes(self):
        expected_prefixes = {
            'Upload shared-foundation fingerprint report': 'foundation-fingerprints-',
            'Upload local QA reports': 'local-qa-',
            'Upload failed CSP fixture report': 'csp-fixture-regressions-',
            'Upload theme-control revision evidence': 'theme-control-revisions-',
            'Upload contrast audit report for fork pull requests': 'contrast-audit-',
            'Upload the validated Pages release artifact': 'validated-site-',
            'Upload third-party runtime inventory': 'third-party-runtime-',
            'Upload live-edge monitoring report': 'live-edge-monitor-',
        }
        uploads = artifact_upload_steps(VALIDATE)
        self.assertEqual(
            set(uploads),
            set(expected_prefixes),
            'update the expected purpose prefixes when validation artifact uploads change',
        )

        synthetic_run = context(run_id='200', run_attempt='3', sha='0123456789abcdef')
        rendered_names = {}
        for upload_step, prefix in expected_prefixes.items():
            with self.subTest(upload_step=upload_step):
                rendered_name = artifact_name(VALIDATE, upload_step, synthetic_run)
                self.assertNotIn('${{', rendered_name, f'unrendered expression in {upload_step}')
                self.assertTrue(
                    rendered_name.startswith(prefix),
                    f'{upload_step} must keep the {prefix!r} purpose prefix',
                )
                rendered_names.setdefault(rendered_name, []).append(upload_step)

        collisions = {
            rendered_name: upload_steps
            for rendered_name, upload_steps in rendered_names.items()
            if len(upload_steps) > 1
        }
        self.assertFalse(
            collisions,
            'validation artifact name collisions: '
            + '; '.join(
                f'{name!r} is shared by upload steps {", ".join(upload_steps)}'
                for name, upload_steps in collisions.items()
            ),
        )

    def test_foundation_fingerprint_report_is_retained_after_verification(self):
        source = job(VALIDATE, 'validate')
        verify_step = step(source, 'Verify pinned cross-site foundation fingerprints')
        upload_step = step(source, 'Upload shared-foundation fingerprint report')
        self.assertIn('--report-file foundation-fingerprint-report.json', verify_step)
        self.assertIn(
            "if: always() && steps.foundation_verification.outcome != 'skipped'",
            upload_step,
        )
        self.assertIn('path: foundation-fingerprint-report.json', upload_step)
        self.assertIn('retention-days: 30', upload_step)
        self.assertIn('if-no-files-found: error', upload_step)
        self.assertRegex(
            upload_step,
            r'(?m)^\s+name: foundation-fingerprints-\$\{\{\s*github\.run_id\s*\}\}-\$\{\{\s*github\.run_attempt\s*\}\}$',
        )
        self.assertLess(
            source.index('- name: Verify pinned cross-site foundation fingerprints'),
            source.index('- name: Upload shared-foundation fingerprint report'),
        )

    def test_theme_control_fetches_pinned_foundations_before_reviewed_checkouts(self):
        source = job(VALIDATE, 'validate')
        fetch_step = step(source, 'Verify pinned theme-control foundation revisions are fetchable')
        self.assertIn(
            'git -C "$probe_dir" fetch --no-tags --depth=1 --filter=tree:0',
            fetch_step,
        )
        self.assertIn('git remote get-url origin', fetch_step)
        self.assertIn('https://github.com/OKHP3/Glee-fullyTools.git', fetch_step)
        self.assertIn('https://github.com/OKHP3/AskJamie.git', fetch_step)
        self.assertIn(
            'foundation revision could not be fetched from',
            fetch_step,
        )
        self.assertIn(
            'fetched unexpected revision',
            fetch_step,
        )
        for site in FOUNDATION_SITES:
            name = site['name']
            revision_variable = site['revisionVariable']
            with self.subTest(site=name):
                self.assertRegex(
                    fetch_step,
                    rf'"{re.escape(name)}"\s+\\\n\s+"{re.escape(revision_variable)}"',
                )
                self.assertIn(
                    revision_variable,
                    fetch_step,
                    f'{name} fetch gate must use {revision_variable}',
                )

        fetch_position = source.index(
            '- name: Verify pinned theme-control foundation revisions are fetchable',
        )
        for checkout_name in (
            'Checkout reviewed Glee foundation revision',
            'Checkout reviewed AskJamie foundation revision',
        ):
            with self.subTest(checkout=checkout_name):
                self.assertLess(
                    fetch_position,
                    source.index(f'- name: {checkout_name}'),
                    'pinned revision fetches must fail before reviewed checkouts',
                )
        self.assertLess(
            fetch_position,
            source.index('- name: Run shared theme-control regressions'),
            'pinned revision fetches must fail before the browser audit',
        )

    def test_theme_control_fetch_results_are_retained_with_revision_variables(self):
        source = job(VALIDATE, 'validate')
        fetch_step = step(source, 'Verify pinned theme-control foundation revisions are fetchable')
        preserve_step = step(source, 'Preserve pinned foundation fetch failure')
        upload_step = step(source, 'Upload theme-control revision evidence')

        self.assertIn('id: foundation_fetch', fetch_step)
        self.assertIn('continue-on-error: true', fetch_step)
        self.assertIn(
            'Fetch check: %s (%s=%s): FAILED; could not fetch from %s',
            fetch_step,
        )
        self.assertIn(
            'Fetch check: %s (%s=%s): FAILED; fetched unexpected revision %s from %s',
            fetch_step,
        )
        self.assertIn(
            'Fetch check: %s (%s=%s): PASS; fetched %s',
            fetch_step,
        )
        for site in FOUNDATION_SITES:
            with self.subTest(site=site['name']):
                self.assertIn(site['name'], fetch_step)
                self.assertIn(site['revisionVariable'], fetch_step)
        self.assertEqual(fetch_step.count('|| fetch_status=1'), len(FOUNDATION_SITES))
        self.assertIn('exit "$fetch_status"', fetch_step)
        self.assertIn('tee -a theme-control-revisions.txt', fetch_step)

        self.assertIn(
            "if: always() && steps.foundation_fetch.outcome == 'failure'",
            preserve_step,
        )
        self.assertLess(
            source.index('- name: Preserve pinned foundation fetch failure'),
            source.index('- name: Fetch reviewed OKH foundation revision'),
            'failed fetch preflight must be preserved before revision checkouts run',
        )
        self.assertIn('if: always()', upload_step)
        self.assertIn('path: theme-control-revisions.txt', upload_step)
        self.assertIn('retention-days: 30', upload_step)

    def test_theme_control_fetch_helper_reports_an_unavailable_revision_offline(self):
        source = job(VALIDATE, 'validate')
        fetch_step = step(source, 'Verify pinned theme-control foundation revisions are fetchable')
        function_match = re.search(
            r'(?ms)^          verify_revision\(\) \{\n.*?^          \}',
            fetch_step,
        )
        self.assertIsNotNone(function_match, 'missing workflow verify_revision helper')
        helper = textwrap.dedent(function_match.group(0))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture_repository = root / 'empty-foundation.git'
            subprocess.run(
                ['git', 'init', '--bare', str(fixture_repository)],
                check=True,
                capture_output=True,
                text=True,
            )
            environment = os.environ.copy()
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            script = (
                'set -euo pipefail\n'
                f'{helper}\n'
                'verify_revision "FixtureSite" "THEME_CONTROL_FIXTURE_REVISION" '
                f'"{fixture_repository}" "{"1" * 40}"\n'
            )
            result = subprocess.run(
                ['bash', '-c', script],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(result.returncode, 0, 'unavailable revision must fail')
            output = result.stdout + result.stderr
            self.assertIn('FixtureSite', output)
            self.assertIn('THEME_CONTROL_FIXTURE_REVISION', output)
            self.assertIn('foundation revision could not be fetched', output)
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            self.assertIn('FixtureSite (THEME_CONTROL_FIXTURE_REVISION=', evidence)
            self.assertIn('FAILED; could not fetch from', evidence)

    def test_theme_control_fetch_helper_keeps_the_reviewed_sha_after_branch_advances(self):
        source = job(VALIDATE, 'validate')
        fetch_step = step(source, 'Verify pinned theme-control foundation revisions are fetchable')
        function_match = re.search(
            r'(?ms)^          verify_revision\(\) \{\n.*?^          \}',
            fetch_step,
        )
        self.assertIsNotNone(function_match, 'missing workflow verify_revision helper')
        helper = textwrap.dedent(function_match.group(0))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture_repository = root / 'foundation'
            fixture_repository.mkdir()
            subprocess.run(
                ['git', 'init', '--quiet'],
                cwd=fixture_repository,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                ['git', 'config', 'user.name', 'Theme Control Fixture'],
                cwd=fixture_repository,
                check=True,
            )
            subprocess.run(
                ['git', 'config', 'user.email', 'theme-control-fixture@example.invalid'],
                cwd=fixture_repository,
                check=True,
            )
            tracked_file = fixture_repository / 'foundation.txt'
            tracked_file.write_text('reviewed foundation\n', encoding='utf-8')
            subprocess.run(
                ['git', 'add', 'foundation.txt'],
                cwd=fixture_repository,
                check=True,
            )
            subprocess.run(
                ['git', 'commit', '--quiet', '-m', 'reviewed foundation'],
                cwd=fixture_repository,
                check=True,
            )
            reviewed_revision = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                cwd=fixture_repository,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            tracked_file.write_text('later branch tip\n', encoding='utf-8')
            subprocess.run(
                ['git', 'commit', '--all', '--quiet', '-m', 'advance foundation branch'],
                cwd=fixture_repository,
                check=True,
            )
            branch_tip = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                cwd=fixture_repository,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            self.assertNotEqual(reviewed_revision, branch_tip)

            environment = os.environ.copy()
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            script = (
                'set -euo pipefail\n'
                f'{helper}\n'
                'verify_revision "FixtureSite" "THEME_CONTROL_FIXTURE_REVISION" '
                f'"{fixture_repository}" "{reviewed_revision}"\n'
            )
            result = subprocess.run(
                ['bash', '-c', script],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            self.assertIn(
                f'Fetch check: FixtureSite (THEME_CONTROL_FIXTURE_REVISION={reviewed_revision}): '
                f'PASS; fetched {reviewed_revision}',
                evidence,
            )
            self.assertNotIn(branch_tip, evidence)

    def test_theme_control_real_fetch_loop_uses_each_configured_site_revision(self):
        fetch_step = step(
            job(VALIDATE, 'validate'),
            'Verify pinned theme-control foundation revisions are fetchable',
        )
        run_match = re.search(r'(?ms)^\s+run: \|\n(?P<run>.*)\Z', fetch_step)
        self.assertIsNotNone(run_match, 'missing pinned-foundation fetch run block')
        run = textwrap.dedent(run_match['run'])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repositories = {}
            revisions = {}
            for index, site in enumerate(FOUNDATION_SITES, start=1):
                repository = root / f'{site["name"]}-repository'
                repository.mkdir()
                subprocess.run(
                    ['git', 'init', '--quiet'],
                    cwd=repository,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                subprocess.run(
                    ['git', 'config', 'user.name', 'Theme Control Fixture'],
                    cwd=repository,
                    check=True,
                )
                subprocess.run(
                    ['git', 'config', 'user.email', 'theme-control-fixture@example.invalid'],
                    cwd=repository,
                    check=True,
                )
                (repository / 'foundation.txt').write_text(
                    f'{site["name"]} foundation {index}\n',
                    encoding='utf-8',
                )
                subprocess.run(
                    ['git', 'add', 'foundation.txt'],
                    cwd=repository,
                    check=True,
                )
                subprocess.run(
                    ['git', 'commit', '--quiet', '-m', f'{site["name"]} fixture foundation'],
                    cwd=repository,
                    check=True,
                )
                revisions[site['name']] = subprocess.run(
                    ['git', 'rev-parse', 'HEAD'],
                    cwd=repository,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()
                repositories[site['name']] = repository

            subprocess.run(
                ['git', 'init', '--quiet'],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                ['git', 'remote', 'add', 'origin', str(repositories['OKH'])],
                cwd=root,
                check=True,
            )
            git_config = root / 'git-config'
            for site in FOUNDATION_SITES:
                if site['name'] == 'OKH':
                    continue
                subprocess.run(
                    [
                        'git', 'config', '--file', str(git_config), '--add',
                        f'url.{repositories[site["name"]]}.insteadOf',
                        f'https://github.com/{site["repository"]}.git',
                    ],
                    check=True,
                )

            environment = os.environ.copy()
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            environment['GIT_CONFIG_GLOBAL'] = str(git_config)
            for site in FOUNDATION_SITES:
                environment[site['revisionVariable']] = revisions[site['name']]

            result = subprocess.run(
                ['bash', '-c', run],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            for site in FOUNDATION_SITES:
                with self.subTest(site=site['name']):
                    revision = revisions[site['name']]
                    self.assertEqual(len(revision), 40)
                    self.assertIn(
                        f'Fetch check: {site["name"]} ({site["revisionVariable"]}={revision}): '
                        f'PASS; fetched {revision}',
                        evidence,
                    )

    def test_theme_control_fetch_step_checks_later_sites_after_an_earlier_fetch_fails(self):
        fetch_step = step(
            job(VALIDATE, 'validate'),
            'Verify pinned theme-control foundation revisions are fetchable',
        )
        run_match = re.search(r'(?ms)^\s+run: \|\n(?P<run>.*)\Z', fetch_step)
        self.assertIsNotNone(run_match, 'missing pinned-foundation fetch run block')
        run = textwrap.dedent(run_match['run'])

        fake_git = '''#!/usr/bin/env bash
set -euo pipefail
if [[ "$1" == "remote" && "$2" == "get-url" && "$3" == "origin" ]]; then
  printf '%s\\n' "https://github.com/OKHP3/OverKill-Hill.git"
  exit 0
fi
if [[ "$1" != "-C" ]]; then
  printf 'unexpected git invocation: %s\\n' "$*" >&2
  exit 90
fi
probe_dir="$2"
site="${probe_dir##*/}"
shift 2
case "$1" in
  init)
    exit 0
    ;;
  fetch)
    printf '%s\\n' "$site" >> "$THEME_CONTROL_FETCH_ATTEMPTS"
    if [[ "$site" == "$THEME_CONTROL_FAIL_SITE" ]]; then
      exit 1
    fi
    exit 0
    ;;
  rev-parse)
    case "$site" in
      OKH) printf '%s\\n' "$THEME_CONTROL_OKH_REVISION" ;;
      Glee) printf '%s\\n' "$THEME_CONTROL_GLEE_REVISION" ;;
      AskJamie) printf '%s\\n' "$THEME_CONTROL_ASKJAMIE_REVISION" ;;
      *) printf 'unexpected site: %s\\n' "$site" >&2; exit 91 ;;
    esac
    exit 0
    ;;
  *)
    printf 'unexpected git command: %s\\n' "$*" >&2
    exit 92
    ;;
esac
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            git_stub = bin_dir / 'git'
            git_stub.write_text(fake_git, encoding='utf-8')
            git_stub.chmod(0o755)
            attempts_path = root / 'fetch-attempts.txt'
            environment = os.environ.copy()
            environment['PATH'] = str(bin_dir) + os.pathsep + environment['PATH']
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            environment['THEME_CONTROL_FETCH_ATTEMPTS'] = str(attempts_path)
            environment['THEME_CONTROL_FAIL_SITE'] = 'OKH'
            revisions = {
                'THEME_CONTROL_OKH_REVISION': '1' * 40,
                'THEME_CONTROL_GLEE_REVISION': '2' * 40,
                'THEME_CONTROL_ASKJAMIE_REVISION': '3' * 40,
            }
            environment.update(revisions)

            result = subprocess.run(
                ['bash', '-c', run],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertEqual(
                attempts_path.read_text(encoding='utf-8').splitlines(),
                [site['name'] for site in FOUNDATION_SITES],
            )
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            self.assertIn(
                'Fetch check: OKH (THEME_CONTROL_OKH_REVISION='
                + revisions['THEME_CONTROL_OKH_REVISION']
                + '): FAILED; could not fetch',
                evidence,
            )
            for site in FOUNDATION_SITES[1:]:
                revision = revisions[site['revisionVariable']]
                self.assertIn(
                    f'Fetch check: {site["name"]} ({site["revisionVariable"]}={revision}): '
                    f'PASS; fetched {revision}',
                    evidence,
                )

    def test_theme_control_fetch_step_rejects_and_retains_malformed_pins(self):
        fetch_step = step(
            job(VALIDATE, 'validate'),
            'Verify pinned theme-control foundation revisions are fetchable',
        )
        run_match = re.search(r'(?ms)^\s+run: \|\n(?P<run>.*)\Z', fetch_step)
        self.assertIsNotNone(run_match, 'missing pinned-foundation fetch run block')
        run = textwrap.dedent(run_match['run'])

        fake_git = '''#!/usr/bin/env bash
set -euo pipefail
if [[ "$1" == "remote" && "$2" == "get-url" && "$3" == "origin" ]]; then
  printf '%s\\n' "https://github.com/OKHP3/OverKill-Hill.git"
  exit 0
fi
if [[ "$1" != "-C" ]]; then
  printf 'unexpected git invocation: %s\\n' "$*" >&2
  exit 90
fi
probe_dir="$2"
site="${probe_dir##*/}"
shift 2
case "$1" in
  init)
    exit 0
    ;;
  fetch)
    printf '%s\\n' "$site" >> "$THEME_CONTROL_FETCH_ATTEMPTS"
    exit 0
    ;;
  rev-parse)
    case "$site" in
      Glee) printf '%s\\n' "$THEME_CONTROL_GLEE_REVISION" ;;
      AskJamie) printf '%s\\n' "$THEME_CONTROL_ASKJAMIE_REVISION" ;;
      *) printf 'unexpected revision lookup for site: %s\\n' "$site" >&2; exit 91 ;;
    esac
    exit 0
    ;;
  *)
    printf 'unexpected git command: %s\\n' "$*" >&2
    exit 92
    ;;
esac
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            git_stub = bin_dir / 'git'
            git_stub.write_text(fake_git, encoding='utf-8')
            git_stub.chmod(0o755)
            attempts_path = root / 'fetch-attempts.txt'
            environment = os.environ.copy()
            environment['PATH'] = str(bin_dir) + os.pathsep + environment['PATH']
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            environment['THEME_CONTROL_FETCH_ATTEMPTS'] = str(attempts_path)
            environment['THEME_CONTROL_OKH_REVISION'] = 'not-a-commit'
            environment['THEME_CONTROL_GLEE_REVISION'] = '2' * 40
            environment['THEME_CONTROL_ASKJAMIE_REVISION'] = '3' * 40

            result = subprocess.run(
                ['bash', '-c', run],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertEqual(
                attempts_path.read_text(encoding='utf-8').splitlines(),
                ['Glee', 'AskJamie'],
                'the malformed OKH pin should not fetch, while later sites still should',
            )
            for site in FOUNDATION_SITES:
                with self.subTest(site=site['name']):
                    self.assertIn(
                        f'Checking pinned revision for {site["name"]} '
                        f'({site["revisionVariable"]}=',
                        result.stdout,
                    )

            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            self.assertIn(
                'Fetch check: OKH (THEME_CONTROL_OKH_REVISION=not-a-commit): FAILED; '
                'invalid revision pin (expected a full lowercase 40-character commit SHA)',
                evidence,
            )
            for site in FOUNDATION_SITES[1:]:
                revision = environment[site['revisionVariable']]
                self.assertIn(
                    f'Fetch check: {site["name"]} ({site["revisionVariable"]}={revision}): '
                    f'PASS; fetched {revision}',
                    evidence,
                )

    def test_theme_control_fetch_step_classifies_repository_access_failures(self):
        fetch_step = step(
            job(VALIDATE, 'validate'),
            'Verify pinned theme-control foundation revisions are fetchable',
        )
        run_match = re.search(r'(?ms)^\s+run: \|\n(?P<run>.*)\Z', fetch_step)
        self.assertIsNotNone(run_match, 'missing pinned-foundation fetch run block')
        run = textwrap.dedent(run_match['run'])
        fake_git = '''#!/usr/bin/env bash
set -euo pipefail
if [[ "$1" == "remote" && "$2" == "get-url" && "$3" == "origin" ]]; then
  printf '%s\\n' "https://github.com/OKHP3/OverKill-Hill.git"
  exit 0
fi
if [[ "$1" != "-C" ]]; then
  printf 'unexpected git invocation: %s\\n' "$*" >&2
  exit 90
fi
probe_dir="$2"
site="${probe_dir##*/}"
shift 2
case "$1" in
  init)
    exit 0
    ;;
  fetch)
    printf '%s\\n' "$site" >> "$THEME_CONTROL_FETCH_ATTEMPTS"
    if [[ "$site" == "OKH" ]]; then
      printf '%s\\n' "$THEME_CONTROL_FETCH_DIAGNOSTIC" >&2
      exit 128
    fi
    exit 0
    ;;
  rev-parse)
    case "$site" in
      Glee) printf '%s\\n' "$THEME_CONTROL_GLEE_REVISION" ;;
      AskJamie) printf '%s\\n' "$THEME_CONTROL_ASKJAMIE_REVISION" ;;
      *) printf 'unexpected revision lookup for site: %s\\n' "$site" >&2; exit 91 ;;
    esac
    exit 0
    ;;
  *)
    printf 'unexpected git command: %s\\n' "$*" >&2
    exit 92
    ;;
esac
'''

        diagnostics = (
            ('Permission denied (publickey).', 'permission'),
            ("fatal: Authentication failed for 'https://github.com/OKHP3/OverKill-Hill.git'", 'permission'),
            (
                "remote: API rate limit exceeded for 192.0.2.10.\n"
                "fatal: unable to access 'https://github.com/OKHP3/OverKill-Hill.git': "
                'The requested URL returned error: 403',
                'rate-limit',
            ),
            (
                "remote: You have exceeded a secondary rate limit. Please wait a few minutes.\n"
                "fatal: unable to access 'https://github.com/OKHP3/OverKill-Hill.git': "
                'The requested URL returned error: 403',
                'rate-limit',
            ),
        )
        for diagnostic, category in diagnostics:
            with self.subTest(diagnostic=diagnostic):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    bin_dir = root / 'bin'
                    bin_dir.mkdir()
                    git_stub = bin_dir / 'git'
                    git_stub.write_text(fake_git, encoding='utf-8')
                    git_stub.chmod(0o755)
                    attempts_path = root / 'fetch-attempts.txt'
                    environment = os.environ.copy()
                    environment['PATH'] = str(bin_dir) + os.pathsep + environment['PATH']
                    environment['RUNNER_TEMP'] = str(root / 'runner-temp')
                    environment['THEME_CONTROL_FETCH_ATTEMPTS'] = str(attempts_path)
                    environment['THEME_CONTROL_FETCH_DIAGNOSTIC'] = diagnostic
                    revisions = {
                        'THEME_CONTROL_OKH_REVISION': '1' * 40,
                        'THEME_CONTROL_GLEE_REVISION': '2' * 40,
                        'THEME_CONTROL_ASKJAMIE_REVISION': '3' * 40,
                    }
                    environment.update(revisions)

                    result = subprocess.run(
                        ['bash', '-c', run],
                        cwd=root,
                        env=environment,
                        capture_output=True,
                        text=True,
                    )

                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertEqual(
                        attempts_path.read_text(encoding='utf-8').splitlines(),
                        [site['name'] for site in FOUNDATION_SITES],
                    )
                    evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
                    expected_category = (
                        'temporary GitHub rate limit'
                        if category == 'rate-limit'
                        else 'repository permission/authentication denied'
                    )
                    self.assertIn(
                        'Fetch check: OKH (THEME_CONTROL_OKH_REVISION='
                        + revisions['THEME_CONTROL_OKH_REVISION']
                        + f'): FAILED; {expected_category} from '
                        'https://github.com/OKHP3/OverKill-Hill.git (git exit code 128)',
                        evidence,
                    )
                    self.assertIn(f'Git diagnostic: {diagnostic.replace(chr(10), " | ")}', evidence)
                    self.assertNotIn('could not fetch from', evidence)
                    for site in FOUNDATION_SITES[1:]:
                        revision = revisions[site['revisionVariable']]
                        self.assertIn(
                            f'Fetch check: {site["name"]} ({site["revisionVariable"]}={revision}): '
                            f'PASS; fetched {revision}',
                            evidence,
                        )

    def test_theme_control_fetch_step_retains_multiple_revision_mismatches(self):
        fetch_step = step(
            job(VALIDATE, 'validate'),
            'Verify pinned theme-control foundation revisions are fetchable',
        )
        run_match = re.search(r'(?ms)^\s+run: \|\n(?P<run>.*)\Z', fetch_step)
        self.assertIsNotNone(run_match, 'missing pinned-foundation fetch run block')
        run = textwrap.dedent(run_match['run'])

        fake_git = '''#!/usr/bin/env bash
set -euo pipefail
if [[ "$1" == "remote" && "$2" == "get-url" && "$3" == "origin" ]]; then
  printf '%s\\n' "https://github.com/OKHP3/OverKill-Hill.git"
  exit 0
fi
if [[ "$1" != "-C" ]]; then
  printf 'unexpected git invocation: %s\\n' "$*" >&2
  exit 90
fi
probe_dir="$2"
site="${probe_dir##*/}"
shift 2
case "$1" in
  init)
    exit 0
    ;;
  fetch)
    printf '%s\\n' "$site" >> "$THEME_CONTROL_FETCH_ATTEMPTS"
    exit 0
    ;;
  rev-parse)
    case "$site" in
      OKH) printf '%s\\n' "$THEME_CONTROL_OKH_FETCHED_REVISION" ;;
      Glee) printf '%s\\n' "$THEME_CONTROL_GLEE_FETCHED_REVISION" ;;
      AskJamie) printf '%s\\n' "$THEME_CONTROL_ASKJAMIE_FETCHED_REVISION" ;;
      *) printf 'unexpected site: %s\\n' "$site" >&2; exit 91 ;;
    esac
    exit 0
    ;;
  *)
    printf 'unexpected git command: %s\\n' "$*" >&2
    exit 92
    ;;
esac
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            git_stub = bin_dir / 'git'
            git_stub.write_text(fake_git, encoding='utf-8')
            git_stub.chmod(0o755)
            attempts_path = root / 'fetch-attempts.txt'
            environment = os.environ.copy()
            environment['PATH'] = str(bin_dir) + os.pathsep + environment['PATH']
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            environment['THEME_CONTROL_FETCH_ATTEMPTS'] = str(attempts_path)

            expected_revisions = {
                'THEME_CONTROL_OKH_REVISION': '1' * 40,
                'THEME_CONTROL_GLEE_REVISION': '2' * 40,
                'THEME_CONTROL_ASKJAMIE_REVISION': '3' * 40,
            }
            fetched_revisions = {
                'THEME_CONTROL_OKH_FETCHED_REVISION': 'a' * 40,
                'THEME_CONTROL_GLEE_FETCHED_REVISION': 'b' * 40,
                'THEME_CONTROL_ASKJAMIE_FETCHED_REVISION': expected_revisions[
                    'THEME_CONTROL_ASKJAMIE_REVISION'
                ],
            }
            environment.update(expected_revisions)
            environment.update(fetched_revisions)

            result = subprocess.run(
                ['bash', '-c', run],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertEqual(
                attempts_path.read_text(encoding='utf-8').splitlines(),
                [site['name'] for site in FOUNDATION_SITES],
            )
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            for site, fetched_variable in zip(
                FOUNDATION_SITES,
                (
                    'THEME_CONTROL_OKH_FETCHED_REVISION',
                    'THEME_CONTROL_GLEE_FETCHED_REVISION',
                ),
            ):
                with self.subTest(site=site['name']):
                    expected = expected_revisions[site['revisionVariable']]
                    actual = fetched_revisions[fetched_variable]
                    expected_line = (
                        f'Fetch check: {site["name"]} ({site["revisionVariable"]}={expected}): '
                        f'FAILED; fetched unexpected revision {actual} from '
                    )
                    self.assertIn(expected_line, evidence)
            askjamie = FOUNDATION_SITES[2]
            askjamie_revision = expected_revisions[askjamie['revisionVariable']]
            self.assertIn(
                f'Fetch check: AskJamie (THEME_CONTROL_ASKJAMIE_REVISION='
                f'{askjamie_revision}): PASS; fetched {askjamie_revision}',
                evidence,
            )

    def test_theme_control_sites_use_all_reviewed_checkout_revisions(self):
        source = job(VALIDATE, 'validate')
        theme_step = step(source, 'Run shared theme-control regressions')
        sites = FOUNDATION_SITES
        self.assertEqual(len(sites), 3, 'shared foundation contract must contain exactly three reviewed sites')
        expected_names = {site['name'] for site in sites}
        self.assertEqual(
            len(expected_names),
            len(sites),
            'shared foundation contract must not contain duplicate site names',
        )
        configured_match = re.search(
            r'THEME_CONTROL_SITES: >-\n(?P<json>.*?)\n\s+run:',
            theme_step,
            re.S,
        )
        if configured_match is None:
            self.fail('missing THEME_CONTROL_SITES configuration')
        configured_entries = json.loads(
            ''.join(line.strip() for line in configured_match['json'].splitlines())
        )
        expected_paths = {site['name']: site['checkoutPath'] for site in sites}
        configured = {}
        for site in configured_entries:
            name = site.get('name')
            if name in configured:
                expected_path = expected_paths.get(name, site.get('root', '<unknown>'))
                self.fail(
                    f'duplicate THEME_CONTROL_SITES site {name!r}; '
                    f'expected checkout path {expected_path}',
                )
            configured[name] = site

        self.assertEqual(
            len(configured_entries),
            len(expected_names),
            'THEME_CONTROL_SITES must contain exactly the three reviewed sites',
        )
        self.assertEqual(
            set(configured),
            expected_names,
            'THEME_CONTROL_SITES must contain exactly OKH, Glee, and AskJamie',
        )

        for site in sites:
            name = site['name']
            expected_path = site['checkoutPath']
            revision_variable = site['revisionVariable']
            checkout_name = site['checkoutStep']
            expected_repository = site.get('repository')
            with self.subTest(site=name):
                configured_site = configured.get(name)
                self.assertIsNotNone(
                    configured_site,
                    f'{name} expected THEME_CONTROL_SITES root {expected_path}',
                )
                self.assertEqual(
                    configured_site.get('root') if configured_site else None,
                    expected_path,
                    f'{name} expected THEME_CONTROL_SITES root {expected_path}',
                )

                revision_match = re.search(
                    rf'(?m)^\s+{re.escape(revision_variable)}: ([0-9a-f]{{40}})$', source,
                )
                self.assertIsNotNone(revision_match, f'{name} requires a full immutable SHA')
                revision = revision_match[1]
                self.assertEqual(
                    configured_site.get('revision') if configured_site else None,
                    revision,
                    f'{name} expected THEME_CONTROL_SITES revision from the accepted workflow pin',
                )
                if configured_site:
                    self.assertIn(revision_variable, source)

                try:
                    checkout_step = step(source, checkout_name)
                except AssertionError:
                    self.fail(
                        f'{name} expected checkout path {expected_path} and '
                        f'full-SHA revision {revision_variable}',
                    )
                checkout_path_match = re.search(r'(?m)^\s+path: (.+)$', checkout_step)
                checkout_path = checkout_path_match[1] if checkout_path_match else '.'
                self.assertEqual(
                    checkout_path,
                    expected_path,
                    f'{name} expected checkout path {expected_path}',
                )

                if name == 'OKH':
                    try:
                        fetch_step = step(source, 'Fetch reviewed OKH foundation revision')
                    except AssertionError:
                        self.fail(
                            f'{name} expected fetched full-SHA revision for {expected_path}',
                        )
                    self.assertRegex(
                        fetch_step,
                        r'git fetch --no-tags --depth=1 origin "\$THEME_CONTROL_OKH_REVISION"',
                        f'{name} expected fetched full-SHA revision for {expected_path}',
                    )
                else:
                    self.assertIn(
                        f'repository: {expected_repository}',
                        checkout_step,
                        f'{name} expected repository {expected_repository} at {expected_path}',
                    )
                    expected_ref = '${{ env.' + revision_variable + ' }}'
                    self.assertIn(
                        f'ref: {expected_ref}',
                        checkout_step,
                        f'{name} expected checkout ref {revision_variable} for {expected_path}',
                    )

    def test_workflow_cancellation_cannot_reach_deployment(self):
        self.assertNotRegex(VALIDATE, r'(?m)^concurrency:')
        self.assertNotRegex(PAGES, r'(?m)^concurrency:')
        deploy = job(PAGES, 'deploy')
        self.assertIn('needs: validate', deploy)
        self.assertIn('cancel-in-progress: false', deploy)
        self.assertEqual(group(deploy, context()), 'pages')

    def test_standalone_and_reusable_push_do_not_collide(self):
        source = job(VALIDATE, 'validate')
        self.assertNotEqual(group(source, context()), group(source, context(workflow='Publish GitHub Pages')))

    def test_rapid_pushes_and_old_rerun_do_not_cancel_latest(self):
        source = job(VALIDATE, 'validate')
        for workflow in ('Site Validation', 'Publish GitHub Pages'):
            old = group(source, context(workflow=workflow, run_id='100', run_attempt='2'))
            latest = group(source, context(workflow=workflow, run_id='101'))
            self.assertNotEqual(old, latest)

    def test_dispatch_and_push_and_separate_dispatches_are_isolated(self):
        source = job(VALIDATE, 'validate')
        cases = [context(), context(event_name='workflow_dispatch'),
                 context(event_name='workflow_dispatch', run_id='101')]
        self.assertEqual(len({group(source, case) for case in cases}), 3)

    def test_pr_required_name_and_latest_revision_are_preserved(self):
        source = job(VALIDATE, 'validate')
        self.assertIn('name: Validate site HTML, links, and structure', source)
        self.assertIn('cancel-in-progress: true', source)
        first = context(event_name='pull_request', ref='refs/pull/1/merge')
        second = dict(first, run_id='101')
        other = dict(first, ref='refs/pull/2/merge')
        self.assertEqual(group(source, first), group(source, second))
        self.assertNotEqual(group(source, first), group(source, other))
        self.assertRegex(VALIDATE, r'(?m)^  pull_request:')

    def test_monitors_do_not_cancel_manual_validation_or_each_other(self):
        cases = [context(event_name='workflow_dispatch'),
                 context(event_name='workflow_dispatch', run_id='101'),
                 context(event_name='schedule')]
        groups = [group(job(VALIDATE, name), case) for name in
                  ('validate', 'monitor-third-party-runtime', 'monitor-live-edge') for case in cases]
        self.assertEqual(len(set(groups)), len(groups))

    def test_summaries_run_even_after_check_failure(self):
        pages = job(PAGES, 'deploy')
        attempted_guard = (
            "if: always() && steps.live_edge_verification.outcome != 'skipped' "
            "&& steps.live_edge_verification.outcome != ''"
        )
        self.assertRegex(
            step(pages, 'Summarize content delivery and edge policy'),
            r'(?m)^        ' + re.escape(attempted_guard)
            + r'\n        run: python3 scripts/write-actions-summary.py --kind edge',
        )
        skipped_guard = (
            "if: always() && (steps.live_edge_verification.outcome == 'skipped' "
            "|| steps.live_edge_verification.outcome == '')"
        )
        self.assertRegex(
            step(pages, 'Explain skipped live-edge verification'),
            r'(?m)^        ' + re.escape(skipped_guard) + r'$',
        )

        for source, kind in ((job(VALIDATE, 'monitor-live-edge'), 'edge'),
                             (job(VALIDATE, 'monitor-third-party-runtime'), 'external')):
            self.assertRegex(source, rf'if: always\(\)\n        run: python3 scripts/write-actions-summary.py --kind {kind}')

    def test_monitor_artifacts_separate_first_attempts_from_retries(self):
        cases = (
            (
                'monitor-third-party-runtime',
                'Upload third-party runtime inventory',
                'Summarize external availability and first-party failures',
                'upload-third-party-runtime-report',
            ),
            (
                'monitor-live-edge',
                'Upload live-edge monitoring report',
                'Summarize content delivery and edge policy',
                'upload-live-edge-report',
            ),
        )
        first_attempt = context(run_id='100', run_attempt='1')
        retry = context(run_id='100', run_attempt='2')
        for job_name, upload_step, summary_step, upload_id in cases:
            with self.subTest(job=job_name):
                source = job(VALIDATE, job_name)
                first_name = artifact_name(source, upload_step, first_attempt)
                retry_name = artifact_name(source, upload_step, retry)
                self.assertIn('100-1', first_name)
                self.assertIn('100-2', retry_name)
                self.assertNotEqual(first_name, retry_name)
                self.assertIn(
                    f'steps.{upload_id}.outputs.artifact-url',
                    step(source, summary_step),
                )

        same_attempt = context(run_id='200', run_attempt='3')
        third_party_name = artifact_name(
            job(VALIDATE, 'monitor-third-party-runtime'),
            'Upload third-party runtime inventory',
            same_attempt,
        )
        live_edge_name = artifact_name(
            job(VALIDATE, 'monitor-live-edge'),
            'Upload live-edge monitoring report',
            same_attempt,
        )
        self.assertEqual(third_party_name, 'third-party-runtime-200-3')
        self.assertEqual(live_edge_name, 'live-edge-monitor-200-3')
        self.assertTrue(third_party_name.startswith('third-party-runtime-'))
        self.assertTrue(live_edge_name.startswith('live-edge-monitor-'))
        self.assertNotEqual(third_party_name, live_edge_name)

    def test_pages_release_output_matches_uploaded_artifact_name(self):
        synthetic_run = context(
            run_id='200',
            run_attempt='3',
            sha='0123456789abcdef',
        )
        release_output = render_github_expressions(
            job_output(VALIDATE, 'validate', 'release_artifact_name'),
            synthetic_run,
        )
        uploaded_artifact = artifact_name(
            VALIDATE,
            'Upload the validated Pages release artifact',
            synthetic_run,
        )

        self.assertNotIn(
            '${{',
            release_output,
            'jobs.validate.outputs.release_artifact_name has an unsupported expression',
        )
        self.assertNotIn(
            '${{',
            uploaded_artifact,
            'Upload the validated Pages release artifact with.name has an unsupported expression',
        )
        self.assertEqual(
            release_output,
            uploaded_artifact,
            'jobs.validate.outputs.release_artifact_name must match '
            'Upload the validated Pages release artifact with.name',
        )

    def test_validation_artifacts_upload_only_their_intended_reports(self):
        expected_paths = {
            'Upload shared-foundation fingerprint report': ['foundation-fingerprint-report.json'],
            'Upload local QA reports': [
                'test-results/responsive-qa/',
                'test-results/audit-site/',
            ],
            'Upload failed CSP fixture report': ['csp-fixture-report.json'],
            'Upload theme-control revision evidence': ['theme-control-revisions.txt'],
            'Upload contrast audit report for fork pull requests': [
                'contrast-report.txt',
                'contrast-exit-code.txt',
            ],
            'Upload the validated Pages release artifact': ['site-release'],
            'Upload third-party runtime inventory': ['third-party-runtime-report.json'],
            'Upload live-edge monitoring report': ['assets/audit/live-edge-report.json'],
        }
        uploads = artifact_upload_steps(VALIDATE)
        self.assertEqual(
            set(uploads),
            set(expected_paths),
            'update the expected paths when validation artifact uploads change',
        )

        allowed_report_directories = {
            'test-results/responsive-qa/',
            'test-results/audit-site/',
            'site-release',
        }
        for upload_step, expected in expected_paths.items():
            with self.subTest(upload_step=upload_step):
                paths = artifact_paths(uploads[upload_step])
                self.assertTrue(paths, f'{upload_step} must declare at least one upload path')
                for path in paths:
                    self.assertNotIn(path, {'.', './'}, f'{upload_step} cannot upload the repository root')
                    self.assertFalse(path.startswith('/'), f'{upload_step} cannot upload an absolute path')
                    self.assertFalse(path.startswith('./'), f'{upload_step} cannot use a root-relative broad path')
                    self.assertNotIn('..', Path(path.rstrip('/')).parts,
                                     f'{upload_step} cannot upload paths outside the workspace')
                    self.assertFalse(
                        re.search(r'[*?\[\]]', path),
                        f'{upload_step} cannot use broad wildcard upload paths',
                    )
                    if path.endswith('/') or path == 'site-release':
                        self.assertIn(
                            path,
                            allowed_report_directories,
                            f'{upload_step} can only upload purpose-specific report directories',
                        )
                self.assertEqual(
                    paths,
                    expected,
                    f'{upload_step} must retain only its intended report file(s)',
                )

    def test_theme_control_fetch_helper_identifies_a_missing_revision_offline(self):
        source = job(VALIDATE, 'validate')
        fetch_step = step(source, 'Verify pinned theme-control foundation revisions are fetchable')
        function_match = re.search(
            r'(?ms)^          verify_revision\(\) \{\n.*?^          \}',
            fetch_step,
        )
        self.assertIsNotNone(function_match, 'missing workflow verify_revision helper')
        helper = textwrap.dedent(function_match.group(0))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture_repository = root / 'empty-foundation.git'
            subprocess.run(
                ['git', 'init', '--bare', str(fixture_repository)],
                check=True,
                capture_output=True,
                text=True,
            )
            environment = os.environ.copy()
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            script = (
                'set -euo pipefail\n'
                f'{helper}\n'
                'verify_revision "FixtureSite" "THEME_CONTROL_FIXTURE_REVISION" '
                f'"{fixture_repository}" "{"1" * 40}"\n'
            )
            result = subprocess.run(
                ['bash', '-c', script],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(result.returncode, 0, 'unavailable revision must fail')
            output = result.stdout + result.stderr
            self.assertIn('FixtureSite', output)
            self.assertIn('THEME_CONTROL_FIXTURE_REVISION', output)
            self.assertIn('missing pinned object', output)
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            self.assertIn('FixtureSite (THEME_CONTROL_FIXTURE_REVISION=', evidence)
            self.assertIn('FAILED; missing pinned object from', evidence)
            self.assertIn('Git diagnostic for FixtureSite (THEME_CONTROL_FIXTURE_REVISION=', evidence)
            self.assertRegex(evidence, r"couldn't find remote ref|not our ref")

    def test_theme_control_fetch_helper_identifies_a_transient_network_failure(self):
        source = job(VALIDATE, 'validate')
        fetch_step = step(source, 'Verify pinned theme-control foundation revisions are fetchable')
        function_match = re.search(
            r'(?ms)^          verify_revision\(\) \{\n.*?^          \}',
            fetch_step,
        )
        self.assertIsNotNone(function_match, 'missing workflow verify_revision helper')
        helper = textwrap.dedent(function_match.group(0))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_directory = root / 'bin'
            bin_directory.mkdir()
            git_stub = bin_directory / 'git'
            git_stub.write_text(
                textwrap.dedent(
                    """\
                    #!/usr/bin/env bash
                    set -euo pipefail
                    [[ "$1" == "-C" ]] || exit 90
                    shift 2
                    case "$1" in
                      init) exit 0 ;;
                      fetch)
                        printf '%s\\n' "fatal: unable to access 'https://github.com/fixture/repository.git/': Could not resolve host: github.com" >&2
                        exit 128
                        ;;
                      *) exit 91 ;;
                    esac
                    """
                ),
                encoding='utf-8',
            )
            git_stub.chmod(0o755)
            environment = os.environ.copy()
            environment.update({
                'PATH': f'{bin_directory}{os.pathsep}{environment["PATH"]}',
                'RUNNER_TEMP': str(root / 'runner-temp'),
            })
            result = subprocess.run(
                [
                    'bash',
                    '-c',
                    'set -euo pipefail\n'
                    f'{helper}\n'
                    'verify_revision "FixtureSite" "THEME_CONTROL_FIXTURE_REVISION" '
                    '"https://github.com/fixture/repository.git" "0123456789abcdef"\n',
                ],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(result.returncode, 0, 'network failure must fail')
            output = result.stdout + result.stderr
            self.assertIn('FixtureSite (THEME_CONTROL_FIXTURE_REVISION=0123456789abcdef)', output)
            self.assertIn('transient repository/network failure', output)
            self.assertIn('Could not resolve host: github.com', output)
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            self.assertIn(
                'FAILED; transient repository/network failure from '
                'https://github.com/fixture/repository.git (git exit 128)',
                evidence,
            )
            self.assertIn(
                'Git diagnostic for FixtureSite (THEME_CONTROL_FIXTURE_REVISION=0123456789abcdef):',
                evidence,
            )
            self.assertIn('Could not resolve host: github.com', evidence)

    def test_theme_control_fetch_helper_records_a_successful_pinned_revision_offline(self):
        source = job(VALIDATE, 'validate')
        fetch_step = step(source, 'Verify pinned theme-control foundation revisions are fetchable')
        function_match = re.search(
            r'(?ms)^          verify_revision\(\) \{\n.*?^          \}',
            fetch_step,
        )
        self.assertIsNotNone(function_match, 'missing workflow verify_revision helper')
        helper = textwrap.dedent(function_match.group(0))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture_repository = root / 'foundation'
            fixture_repository.mkdir()
            subprocess.run(
                ['git', 'init', '--quiet', str(fixture_repository)],
                check=True,
                capture_output=True,
                text=True,
            )
            fixture_file = fixture_repository / 'foundation.txt'
            fixture_file.write_text('pinned foundation fixture\n', encoding='utf-8')
            subprocess.run(
                ['git', '-C', str(fixture_repository), 'add', 'foundation.txt'],
                check=True,
                capture_output=True,
                text=True,
            )
            commit_environment = os.environ.copy()
            commit_environment.update({
                'GIT_AUTHOR_NAME': 'Fixture',
                'GIT_AUTHOR_EMAIL': 'fixture@example.invalid',
                'GIT_COMMITTER_NAME': 'Fixture',
                'GIT_COMMITTER_EMAIL': 'fixture@example.invalid',
            })
            subprocess.run(
                ['git', '-C', str(fixture_repository), 'commit', '--quiet', '-m', 'fixture'],
                check=True,
                capture_output=True,
                text=True,
                env=commit_environment,
            )
            revision = subprocess.run(
                ['git', '-C', str(fixture_repository), 'rev-parse', 'HEAD'],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            environment = os.environ.copy()
            environment['RUNNER_TEMP'] = str(root / 'runner-temp')
            script = (
                'set -euo pipefail\n'
                f'{helper}\n'
                'verify_revision "FixtureSite" "THEME_CONTROL_FIXTURE_REVISION" '
                f'"{fixture_repository}" "{revision}"\n'
            )
            result = subprocess.run(
                ['bash', '-c', script],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            self.assertEqual(
                evidence,
                f'Fetch check: FixtureSite '
                f'(THEME_CONTROL_FIXTURE_REVISION={revision}): PASS; fetched {revision}\n',
            )

    def test_theme_control_revision_mismatch_records_fetched_sha_and_continues(self):
        fetch_step = step(
            job(VALIDATE, 'validate'),
            'Verify pinned theme-control foundation revisions are fetchable',
        )
        run_marker = '        run: |\n'
        self.assertIn(run_marker, fetch_step, 'missing pinned foundation fetch shell script')
        script = textwrap.dedent(fetch_step.split(run_marker, 1)[1])

        expected = {
            'FixtureOKH': '1' * 40,
            'FixtureGlee': '2' * 40,
            'FixtureAskJamie': '4' * 40,
        }
        fetched = {
            'FixtureOKH': expected['FixtureOKH'],
            'FixtureGlee': '3' * 40,
            'FixtureAskJamie': expected['FixtureAskJamie'],
        }
        sites = [
            {
                'name': site,
                'revisionVariable': f'THEME_CONTROL_{site.upper()}_REVISION',
                'repository': f'fixture/{site.lower()}',
            }
            for site in expected
        ]

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / 'config' / 'theme-control-sites.json'
            config.parent.mkdir()
            config.write_text(json.dumps({'sites': sites}), encoding='utf-8')
            bin_directory = root / 'bin'
            bin_directory.mkdir()
            git_stub = bin_directory / 'git'
            git_stub.write_text(
                textwrap.dedent(
                    """\
                    #!/usr/bin/env bash
                    set -euo pipefail
                    [[ "$1" == "-C" ]] || exit 90
                    probe_dir="$2"
                    site="${probe_dir##*/}"
                    shift 2
                    case "$1" in
                      init) exit 0 ;;
                      fetch)
                        printf '%s\\n' "$site" >> "$GIT_FIXTURE_LOG"
                        exit 0
                        ;;
                      rev-parse)
                        case "$site" in
                          FixtureOKH) printf '%s\\n' "$FIXTURE_OKH_FETCHED" ;;
                          FixtureGlee) printf '%s\\n' "$FIXTURE_GLEE_FETCHED" ;;
                          FixtureAskJamie) printf '%s\\n' "$FIXTURE_ASKJAMIE_FETCHED" ;;
                          *) exit 91 ;;
                        esac
                        ;;
                      *) exit 92 ;;
                    esac
                    """
                ),
                encoding='utf-8',
            )
            git_stub.chmod(0o755)

            environment = os.environ.copy()
            environment.update({
                'PATH': f'{bin_directory}{os.pathsep}{environment["PATH"]}',
                'RUNNER_TEMP': str(root / 'runner-temp'),
                'GIT_FIXTURE_LOG': str(root / 'fetch-attempts.txt'),
                'FIXTURE_OKH_FETCHED': fetched['FixtureOKH'],
                'FIXTURE_GLEE_FETCHED': fetched['FixtureGlee'],
                'FIXTURE_ASKJAMIE_FETCHED': fetched['FixtureAskJamie'],
            })
            for site, revision in expected.items():
                environment[f'THEME_CONTROL_{site.upper()}_REVISION'] = revision

            result = subprocess.run(
                ['bash', '-c', script],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            evidence = (root / 'theme-control-revisions.txt').read_text(encoding='utf-8')
            mismatch = (
                f'Fetch check: FixtureGlee '
                f'(THEME_CONTROL_FIXTUREGLEE_REVISION={expected["FixtureGlee"]}): '
                f'FAILED; fetched unexpected revision {fetched["FixtureGlee"]} '
                'from https://github.com/fixture/fixtureglee.git'
            )
            self.assertIn(mismatch, evidence)
            self.assertIn(
                f'Fetch check: FixtureOKH '
                f'(THEME_CONTROL_FIXTUREOKH_REVISION={expected["FixtureOKH"]}): '
                f'PASS; fetched {fetched["FixtureOKH"]}',
                evidence,
            )
            self.assertIn(
                f'Fetch check: FixtureAskJamie '
                f'(THEME_CONTROL_FIXTUREASKJAMIE_REVISION={expected["FixtureAskJamie"]}): '
                f'PASS; fetched {fetched["FixtureAskJamie"]}',
                evidence,
            )
            self.assertEqual(
                (root / 'fetch-attempts.txt').read_text(encoding='utf-8').splitlines(),
                ['FixtureOKH', 'FixtureGlee', 'FixtureAskJamie'],
            )


if __name__ == '__main__':
    unittest.main()
