#!/usr/bin/env python3
"""Report whether open, labeled Glee foundation PRs match the current main branch.

This is a read-only diagnostic. It never updates a branch or merges a pull
request; GitHub branch protection and review requirements remain authoritative.
"""

import argparse
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


OWNER = 'OKHP3'
REPOSITORY = 'Glee-fullyTools'
BASE_BRANCH = 'main'
FOUNDATION_PR_LABEL = 'foundation-sync'
HISTORICAL_PR_NUMBER = 42
GRAPHQL_PAGE_SIZE = 100
API_ROOT = 'https://api.github.com'


class GitHubAPIError(RuntimeError):
    """A bounded, non-sensitive GitHub API failure."""

    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


def api_get(path):
    root = os.environ.get('GITHUB_API_URL', API_ROOT).rstrip('/')
    headers = {
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'okhp3-foundation-pr-freshness',
        'X-GitHub-Api-Version': '2022-11-28',
    }
    if path.startswith('/graphql?'):
        token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GITHUB_PAT')
        if token:
            headers['Authorization'] = f'Bearer {token}'
    request = Request(
        f'{root}{path}',
        headers=headers,
        method='GET',
    )
    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode('utf-8'))
    except HTTPError as exc:
        message = ''
        try:
            payload = json.loads(exc.read().decode('utf-8'))
            if isinstance(payload, dict) and isinstance(payload.get('message'), str):
                message = payload['message'].lower()
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            pass

        headers = exc.headers or {}
        rate_limited = (
            exc.code == 429
            or (
                exc.code == 403
                and (
                    headers.get('X-RateLimit-Remaining') == '0'
                    or headers.get('Retry-After') is not None
                    or 'rate limit exceeded' in message
                    or 'secondary rate limit' in message
                )
            )
        )
        if rate_limited:
            raise GitHubAPIError(
                f'GitHub API rate limit reached for GET {path} (HTTP {exc.code}). '
                'Wait for the limit to reset or reduce request volume, then rerun '
                'this read-only check. The scan is incomplete and did not evaluate '
                'foundation labels.'
            ) from None
        if exc.code in {401, 403}:
            cause = (
                'GitHub rejected API authentication'
                if exc.code == 401
                else 'GitHub denied API access'
            )
            raise GitHubAPIError(
                f'{cause} for GET {path} (HTTP {exc.code}). Confirm the check '
                'identity has read access to the repository and pull requests, then '
                'rerun this read-only check. The scan is incomplete and did not '
                'evaluate foundation labels.'
            ) from None
        raise GitHubAPIError(
            f'GitHub API GET {path} returned HTTP {exc.code}',
            status_code=exc.code,
        ) from None
    except URLError as exc:
        raise GitHubAPIError(
            f'GitHub API GET {path} failed: {exc.reason}'
        ) from None
    except OSError as exc:
        raise GitHubAPIError(
            f'GitHub API GET {path} failed: {type(exc).__name__}'
        ) from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise GitHubAPIError(f'GitHub API GET {path} returned invalid JSON') from None


def verify_foundation_label(get_json):
    path = f'/repos/{OWNER}/{REPOSITORY}/labels/{FOUNDATION_PR_LABEL}'
    try:
        label = get_json(path)
    except GitHubAPIError as exc:
        if exc.status_code == 404:
            raise GitHubAPIError(
                f'Required setup error: the foundation tracking label '
                f'"{FOUNDATION_PR_LABEL}" is missing or unavailable in '
                f'{OWNER}/{REPOSITORY} (GitHub returned HTTP 404). Create or '
                'restore the label, and verify repository access.'
            ) from None
        raise
    if not isinstance(label, dict) or label.get('name') != FOUNDATION_PR_LABEL:
        raise GitHubAPIError(
            f'Required setup error: GitHub did not confirm the exact '
            f'"{FOUNDATION_PR_LABEL}" tracking label in {OWNER}/{REPOSITORY}'
        )
    return {
        'name': FOUNDATION_PR_LABEL,
        'available': True,
    }


def list_open_foundation_prs(get_json):
    matches = []
    cursor = None
    seen_cursors = set()
    query = (
        'query FoundationPullRequests($after: String) { '
        f'repository(owner: "{OWNER}", name: "{REPOSITORY}") {{ '
        f'pullRequests(first: {GRAPHQL_PAGE_SIZE}, after: $after, '
        f'states: OPEN, baseRefName: "{BASE_BRANCH}") {{ '
        'nodes { number baseRefName labels(first: 100) { nodes { name } } } '
        'pageInfo { hasNextPage endCursor } '
        '} } }'
    )
    while True:
        variables = json.dumps({'after': cursor}, separators=(',', ':'))
        response = get_json(
            '/graphql?' + urlencode({'query': query, 'variables': variables})
        )
        if not isinstance(response, dict) or response.get('errors'):
            raise GitHubAPIError('GitHub returned an invalid pull request query')
        data = response.get('data')
        repository = data.get('repository') if isinstance(data, dict) else None
        pull_requests = (
            repository.get('pullRequests')
            if isinstance(repository, dict)
            else None
        )
        if not isinstance(pull_requests, dict):
            raise GitHubAPIError(
                'GitHub returned an invalid open pull request list'
            )
        nodes = pull_requests.get('nodes')
        page_info = pull_requests.get('pageInfo')
        if not isinstance(nodes, list) or not isinstance(page_info, dict):
            raise GitHubAPIError(
                'GitHub returned an invalid open pull request list'
            )
        for pull in nodes:
            if not isinstance(pull, dict):
                raise GitHubAPIError(
                    'GitHub returned an invalid pull request entry'
                )
            base_ref = pull.get('baseRefName')
            number = pull.get('number')
            if not isinstance(base_ref, str) or not isinstance(number, int):
                raise GitHubAPIError(
                    'GitHub returned a pull request without base or number details'
                )
            labels = pull.get('labels')
            label_nodes = labels.get('nodes') if isinstance(labels, dict) else None
            if not isinstance(label_nodes, list) or any(
                not isinstance(label, dict)
                or not isinstance(label.get('name'), str)
                for label in label_nodes
            ):
                raise GitHubAPIError(
                    'GitHub returned a pull request with invalid labels'
                )
            if base_ref == BASE_BRANCH and any(
                label['name'] == FOUNDATION_PR_LABEL for label in label_nodes
            ):
                matches.append({'number': number})
        has_next_page = page_info.get('hasNextPage')
        if not isinstance(has_next_page, bool):
            raise GitHubAPIError(
                'GitHub returned invalid pull request pagination details'
            )
        if not has_next_page:
            return matches
        next_cursor = page_info.get('endCursor')
        if not isinstance(next_cursor, str) or next_cursor in seen_cursors:
            raise GitHubAPIError(
                'GitHub returned invalid pull request pagination details'
            )
        seen_cursors.add(next_cursor)
        cursor = next_cursor


def compare_main_to_head(get_json, current_main_sha, head_sha):
    comparison = get_json(
        f'/repos/{OWNER}/{REPOSITORY}/compare/'
        f'{current_main_sha}...{head_sha}'
    )
    if not isinstance(comparison, dict):
        raise GitHubAPIError('GitHub returned an invalid commit comparison')
    try:
        behind_by = int(comparison['behind_by'])
        ahead_by = int(comparison['ahead_by'])
    except (KeyError, TypeError, ValueError):
        raise GitHubAPIError('GitHub returned an incomplete commit comparison') from None
    return {
        'status': comparison.get('status', 'unknown'),
        'aheadBy': ahead_by,
        'behindBy': behind_by,
        'mergeBaseRevision': (
            comparison.get('merge_base_commit', {}).get('sha')
            if isinstance(comparison.get('merge_base_commit'), dict)
            else None
        ),
    }


def classify_open_pr(pull, current_main_sha, comparison):
    mergeable = pull.get('mergeable')
    mergeable_state = pull.get('mergeable_state') or 'unknown'
    if mergeable is False or mergeable_state == 'dirty':
        status = 'CONFLICT'
        action = (
            f'Update this branch against Glee main at {current_main_sha}, resolve '
            'the conflicts on the PR branch, rerun required checks, and satisfy '
            'required reviews. Resolve all review conversations and merge only '
            'through the protected PR.'
        )
    elif comparison['behindBy'] > 0 or mergeable_state == 'behind':
        status = 'BEHIND'
        action = (
            f'Bring this branch up to date with Glee main at {current_main_sha}; '
            'then rerun required checks and refresh any required approvals. '
            'Resolve all review conversations and merge only through the '
            'protected PR.'
        )
    elif mergeable is None or mergeable_state == 'unknown':
        status = 'UNKNOWN'
        action = (
            'Rerun this read-only check after GitHub computes mergeability. Do not '
            'treat unknown status as approval or merge readiness.'
        )
    elif mergeable_state in {'blocked', 'unstable', 'draft'} or pull.get('draft'):
        status = 'PROTECTED_CHECKS_PENDING'
        action = (
            'No base update is detected. Complete required checks and approvals, '
            'resolve all review conversations, and merge only through the '
            'protected PR.'
        )
    else:
        status = 'CURRENT'
        action = (
            'No base reconciliation is needed. Complete required checks and '
            'approvals, resolve all review conversations, and merge only through '
            'the protected PR.'
        )

    base = pull.get('base', {})
    head = pull.get('head', {})
    return {
        'number': pull.get('number'),
        'status': status,
        'headBranch': head.get('ref'),
        'headRevision': head.get('sha'),
        'prBaseRevision': base.get('sha'),
        'currentBaseRevision': current_main_sha,
        'mergeableState': mergeable_state,
        'comparison': comparison,
        'requiredAction': action,
    }


def collect_report(get_json=None):
    get_json = get_json or api_get
    tracking_label = verify_foundation_label(get_json)
    branch = get_json(f'/repos/{OWNER}/{REPOSITORY}/branches/{BASE_BRANCH}')
    if not isinstance(branch, dict):
        raise GitHubAPIError('GitHub returned an invalid Glee main branch record')
    current_main_sha = branch.get('commit', {}).get('sha')
    if not current_main_sha:
        raise GitHubAPIError('GitHub did not return the current Glee main revision')

    candidates = list_open_foundation_prs(get_json)
    if candidates:
        checks = []
        for candidate in candidates:
            number = candidate.get('number')
            if not isinstance(number, int):
                raise GitHubAPIError(
                    'GitHub returned a foundation pull request without a number'
                )
            pull = get_json(
                f'/repos/{OWNER}/{REPOSITORY}/pulls/{number}'
            )
            if not isinstance(pull, dict):
                raise GitHubAPIError(
                    f'GitHub returned an invalid record for PR #{number}'
                )
            if pull.get('state') != 'open':
                checks.append({
                    'number': number,
                    'status': 'CLOSED_DURING_CHECK',
                    'headBranch': pull.get('head', {}).get('ref'),
                    'headRevision': pull.get('head', {}).get('sha'),
                    'currentBaseRevision': current_main_sha,
                    'requiredAction': (
                        'Refresh the read-only status before acting; this pull '
                        'request closed while the check was running.'
                    ),
                })
                continue
            head_sha = pull.get('head', {}).get('sha')
            if not head_sha:
                raise GitHubAPIError(
                    f'GitHub did not return the head revision for PR #{number}'
                )
            comparison = compare_main_to_head(
                get_json, current_main_sha, head_sha
            )
            checks.append(classify_open_pr(pull, current_main_sha, comparison))

        statuses = {check['status'] for check in checks}
        if 'CONFLICT' in statuses:
            status = 'CONFLICT'
        elif 'BEHIND' in statuses:
            status = 'BEHIND'
        elif 'UNKNOWN' in statuses or 'CLOSED_DURING_CHECK' in statuses:
            status = 'UNKNOWN'
        elif 'PROTECTED_CHECKS_PENDING' in statuses:
            status = 'PROTECTED_CHECKS_PENDING'
        else:
            status = 'CURRENT'
        return {
            'repository': f'{OWNER}/{REPOSITORY}',
            'baseBranch': BASE_BRANCH,
            'trackingLabel': tracking_label,
            'currentBaseRevision': current_main_sha,
            'status': status,
            'openFoundationPullRequests': checks,
            'requiredAction': (
                'Review each open foundation PR status below. This diagnostic '
                'does not update branches or merge pull requests.'
            ),
        }

    historical = get_json(
        f'/repos/{OWNER}/{REPOSITORY}/pulls/{HISTORICAL_PR_NUMBER}'
    )
    if not isinstance(historical, dict):
        raise GitHubAPIError(
            f'GitHub returned an invalid record for PR #{HISTORICAL_PR_NUMBER}'
        )
    historical_head = historical.get('head', {}).get('sha')
    comparison = (
        compare_main_to_head(get_json, current_main_sha, historical_head)
        if historical_head
        else None
    )
    merged_at = historical.get('merged_at')
    if merged_at:
        action = (
            f'No rebase or update is required for historical PR '
            f'#{HISTORICAL_PR_NUMBER}; it was already merged. Its old branch is '
            'not a live release candidate. For new foundation work, create a '
            f'fresh branch from current Glee main at {current_main_sha} and use '
            'the protected PR workflow.'
        )
        historical_status = 'MERGED'
    else:
        action = (
            f'No open foundation-sync PR targets Glee main. PR '
            f'#{HISTORICAL_PR_NUMBER} is not merged; if its work is still needed, '
            f'create a fresh branch from current Glee main at {current_main_sha} '
            'and continue through the protected PR workflow.'
        )
        historical_status = 'CLOSED' if historical.get('state') == 'closed' else 'NOT_FOUND'

    return {
        'repository': f'{OWNER}/{REPOSITORY}',
        'baseBranch': BASE_BRANCH,
        'trackingLabel': tracking_label,
        'currentBaseRevision': current_main_sha,
        'status': 'NO_OPEN_FOUNDATION_PR',
        'openFoundationPullRequests': [],
        'historicalPullRequest': {
            'number': HISTORICAL_PR_NUMBER,
            'status': historical_status,
            'headBranch': historical.get('head', {}).get('ref'),
            'headRevision': historical_head,
            'mergedAt': merged_at,
            'mergeCommitRevision': historical.get('merge_commit_sha'),
            'comparison': comparison,
        },
        'requiredAction': action,
    }


def inline_code(value):
    return '`' + str(value).replace('`', '&#96;') + '`'


def render_summary(report):
    current_sha = report.get('currentBaseRevision') or 'unavailable'
    lines = [
        '## Glee foundation PR freshness',
        '',
        f'Current Glee {inline_code("main")} base revision: {inline_code(current_sha)}',
        f"Status: **{report.get('status', 'UNKNOWN')}**",
        '',
    ]
    tracking_label = report.get('trackingLabel')
    if tracking_label:
        availability = (
            'available' if tracking_label.get('available') else 'unavailable'
        )
        lines.extend([
            f"Tracking label {inline_code(tracking_label.get('name', 'unknown'))}: "
            f'**{availability}**',
            '',
        ])
    checks = report.get('openFoundationPullRequests', [])
    if checks:
        for check in checks:
            lines.extend([
                f"### PR #{check.get('number')} — {check.get('status')}",
                f"- Branch: {inline_code(check.get('headBranch', 'unknown'))}",
                f"- PR head revision: {inline_code(check.get('headRevision', 'unknown'))}",
                f"- PR's recorded base revision: {inline_code(check.get('prBaseRevision', 'unknown'))}",
                f"- Current Glee main revision: {inline_code(current_sha)}",
                f"- Main commits missing from branch: {check.get('comparison', {}).get('behindBy', 'unknown')}",
                f"- Required action: {check.get('requiredAction', 'Rerun the status check.')}",
                '',
            ])
    else:
        historical = report.get('historicalPullRequest')
        if report.get('status') == 'ERROR':
            lines.append(
                'Open foundation-sync pull request status is unavailable because '
                'this scan did not complete.'
            )
            lines.append('')
        elif historical:
            lines.append(
                f"Historical PR #{historical.get('number')}: "
                f"**{historical.get('status')}**"
            )
            lines.append(
                f"- Former branch: {inline_code(historical.get('headBranch', 'unknown'))}"
            )
            lines.append(
                f"- Former head revision: {inline_code(historical.get('headRevision', 'unknown'))}"
            )
            if historical.get('mergedAt'):
                lines.append(f"- Merged at: {historical['mergedAt']}")
            if historical.get('mergeCommitRevision'):
                lines.append(
                    f"- Merge commit: {inline_code(historical['mergeCommitRevision'])}"
                )
            comparison = historical.get('comparison')
            if comparison and comparison.get('behindBy', 0) > 0:
                lines.append(
                    f"- The merged branch is now behind current main by "
                    f"{comparison['behindBy']} commits; this is expected after "
                    'later main advances.'
                )
            lines.append('')
        else:
            lines.append('No open foundation-sync pull request targets Glee main.')
            lines.append('')
        lines.append(
            f"Required action: {report.get('requiredAction', 'Review the status before acting.')}"
        )
        lines.append('')

    if report.get('error'):
        lines.extend([f"Diagnostic error: {report['error']}", ''])
    lines.append(
        'This check is read-only. It does not update branches, create comments, '
        'or merge PRs. Required branch protection and review-thread resolution '
        'remain in force.'
    )
    return '\n'.join(lines) + '\n'


def write_evidence(report, report_path, summary_path=None):
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
    )
    summary = render_summary(report)
    if summary_path:
        summary_path = Path(summary_path)
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        with summary_path.open('a', encoding='utf-8') as output:
            output.write(summary)
    print(summary, end='')


def exit_code(report):
    status = report.get('status')
    if status in {'BEHIND', 'CONFLICT'}:
        return 1
    if status in {'UNKNOWN', 'ERROR'}:
        return 2
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument(
        '--summary',
        type=Path,
        default=os.environ.get('GITHUB_STEP_SUMMARY'),
    )
    args = parser.parse_args(argv)
    try:
        report = collect_report()
    except (GitHubAPIError, AttributeError, KeyError, TypeError, ValueError) as exc:
        report = {
            'repository': f'{OWNER}/{REPOSITORY}',
            'baseBranch': BASE_BRANCH,
            'currentBaseRevision': None,
            'status': 'ERROR',
            'openFoundationPullRequests': [],
            'requiredAction': (
                'Rerun this read-only check after GitHub API access recovers. '
                'Do not treat this error as evidence that a branch is current.'
            ),
            'error': str(exc),
        }
    write_evidence(report, args.report, args.summary)
    return exit_code(report)


if __name__ == '__main__':
    raise SystemExit(main())
