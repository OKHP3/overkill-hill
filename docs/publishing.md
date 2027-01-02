# Secure GitHub publishing

## Normal release path

Prepare the change on a review branch in this repository and run the relevant
checks from [Site Validation](../.github/workflows/validate.yml). Open a pull
request for review. Merge into protected `main` only within the owner's publication
authorization; passing local checks is not itself a publication instruction.
Use the existing authenticated Git/GitHub workflow. This runbook does not
require a new credential or changes to account permissions.

[Publish GitHub Pages](../.github/workflows/pages.yml) invokes the reusable
validation workflow for the exact release revision. Before regeneration,
validation checks that committed HTML, search data, and universe output are
current. It then builds an allowlisted `site-release` artifact named
`validated-site-<commit-sha>-<run-id>-<producer-attempt>` and exports its exact
name as the reusable workflow output `release_artifact_name`.
From `assets/img/library/`, the artifact takes only the images that a packaged
page, stylesheet, script or data file names.
The deploy job requires that output, downloads the named artifact, and verifies
its commit identity and recorded file hashes and byte lengths with
`scripts/build-release.py --verify` before uploading it to Pages. Schema 3
covers every packaged file except the manifest itself. The manifest is a
trusted-workflow integrity record, not an independent signature. The `pages`
concurrency group queues deployments.

Validations of different commits can overlap, so an older one can finish last.
Just before publishing, the deploy job reads the current `main` commit. If
`main` has moved on, the job skips publishing and the live-edge check, says so
in the run summary, and ends green. The newer commit's own run publishes the
site. If that newer run fails, fix it or push again, because rerunning the older
one won't publish it. To go back to an earlier version, revert the change on
`main`.

The deployment job uses read-only contents access, Pages write access, and
OIDC permission.

Before downloading the artifact, the deploy job checks the Pages source.
Run `gh api repos/OKHP3/overkill-hill/pages --jq .build_type` to confirm it.
The expected result is `workflow`. If the API is unavailable or returns a
different value, deployment stops. Check the workflow log and the repository's
Pages settings before retrying. A passing validation run alone cannot confirm
that Pages published the artifact.

Pages upload and deployment both use
`github-pages-<run-id>-<deployment-attempt>`. A full rerun creates a new
validation artifact. A deploy-only rerun consumes the earlier successful
validation output and creates a new Pages artifact for its own attempt.
Do not infer the producer attempt from the deployment attempt or fall back to
an artifact selected by latest name. Confirm both retry paths from hosted run
evidence before claiming rerun acceptance.

After deployment, confirm the workflow result and the uploaded live-edge
report. A release is not verified solely because a push or merge succeeded.
Read the deployed manifest and checks against the exact intended revision.

## Historical Replit API helper

The former `scripts/push-to-github.py` is archived at
[`scripts/archive/push-to-github.py`](../scripts/archive/push-to-github.py).
It is not an active release command. Its historical PAT-based governance
sync procedure is not a fallback for the normal PR and Pages workflow.
Do not run it for a current site release without a separate, scoped review of
its destinations and behavior.

## Failure diagnosis

- Validation failure: run the same commands from the failed `validate` or
  `browser` job locally and fix the reported file or generated artifact before
  retrying. "Re-run failed jobs" reuses the release artifact, which is kept for
  three days. After that, rerun all jobs.
- Pages failure: confirm the workflow has `pages: write` and `id-token: write`,
  then inspect the failed `upload-pages-artifact` or `deploy-pages` step.
- Authentication failure: inspect the existing Git/GitHub session and report
  the exact blocked operation. Resolve access through the approved account
  workflow; never paste credentials into chat, a file, or a Git remote.

## Read-only live-edge verification

The Pages workflow runs this verifier after deployment, using the deployment
URL and the validated commit SHA. It uploads the resulting JSON as the
`live-edge-report-<run-id>-<deployment-attempt>` release evidence artifact.
The check reads the committed sitemap and generated search index, requests every sitemap route plus
the noindex utility boundaries, checks security and cache headers, verifies
shared CSS/JS fingerprints, and confirms the deployed release manifest:

```bash
python3 scripts/verify-live-edge.py \
  --base https://overkillhill.com \
  --expected-commit "$(git rev-parse HEAD)" \
  --hosting github-pages \
  --accept-blocked \
  --report assets/audit/live-edge-report.json
```

The command is read-only with respect to the site and uses no credentials. It
has a per-request timeout and writes partial results before exiting. A missing
manifest, commit mismatch, artifact hash mismatch, route, generated artifact,
cache policy, or fingerprint is a nonzero failure in the applicable hosting
mode. In strict mode, missing security headers also fail. In
`--hosting github-pages` mode, a missing response header is an explicit `WARN`
accepted as a direct-Pages hosting limitation; it is not delivered protection.
External unavailability remains `BLOCKED`, and any blocked or warning checks
produce `PARTIAL` status rather than a policy pass. Use `--expected-commit` for
release verification. Do not omit `--base` or substitute a guessed deployment
URL.

### Policy layers and evidence

The browser applies the generated per-page CSP and referrer meta tags even
on direct Pages. Run `python3 scripts/check-csp.py` to check the local CSPs.
The [framing directive](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors)
requires a response header. HTTPS redirection alone cannot establish HSTS.

[`_headers`](../_headers) defines the desired full response policy. The CSP
generator maintains its script hashes. In direct Pages mode, the verifier
records missing headers as warnings and stores both `observed_cache_control`
and `expected_cache_control` on blocked cache checks. It records any enforcing
CSP as observed. A report-only policy cannot satisfy an enforcing check.

In strict mode the verifier requires the generated CSP value on the sampled
HTML and structured responses. Cache checks require all three directives
in `public, max-age=300, must-revalidate`, in any order, once each. This
includes the release manifest, feed, sitemap, search data and discovered
assets. A conditional GET returning 304 proves validator support. It does
not prove the browser will revalidate before its freshness lifetime ends.
Stable paths can serve new bytes on a later release, even for an old
`?v=` query. Reserve [immutable caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cache-Control)
for URLs with guaranteed byte retention.

### Rehearsing response headers without moving production

The [hosting decision](../assets/docs/a19-response-header-hosting-decision-2026-09-07.md)
describes a proxy in front of Pages. The [disabled preview rules](../config/hosting/cloudflare-staging/preview-rules.json)
model that option. Neither rule is deployed by this repository. Run
`python3 tests/test-cloudflare-header-proposal.py` for offline checks.

1. Confirm the approved preview hostname, origin routing, TLS certificate,
   provider limits and rollback access. Use an isolated preview of the
   validated public artifact. Verify the release manifest and status codes
   before enabling rules. GitHub Pages may reject an alternate Host header.
2. The JSON keys name two separate Cloudflare phases. Each value is one
   disabled rule for a reserved invalid host. On the approved preview only,
   replace that host with the exact preview name. Add each rule individually
   and retain its ID. Never replace a zone ruleset. The [cache rule](https://developers.cloudflare.com/cache/how-to/cache-rules/create-api/)
   bypasses the extra CDN cache. The [response transform](https://developers.cloudflare.com/rules/transform/response-header-modification/)
   sets browser headers. It cannot change GitHub's upstream cache.
3. Enable only on the preview. Check GET, HEAD and conditional GET for
   pages, assets with and without queries, redirects, a missing route,
   the release manifest and search data. Compare body hashes and status
   codes before and after. Verify one value per field against the
   [preview contract](../config/hosting/cloudflare-staging/_headers).
   Test same-origin and unrelated parent frames, child embeds, search,
   theme switching and popups. Disable the two rules and repeat to
   demonstrate rollback.
4. Keep production unchanged until a separate traffic decision. The preview
   deliberately uses `noindex`, immediate revalidation, a five-minute HSTS
   lifetime and only a framing CSP. **Never apply the preview rules to the
   public hostname.** The full target requires release-bound CSP handling,
   a decision on reporting and a subdomain review before any broad HSTS
   commitment. The generated CSP exceeds the [Pages static header line limit](https://developers.cloudflare.com/pages/configuration/headers/).
   A passing preview cannot satisfy the full strict policy.
5. Before any approved cutover, coordinate the Pages and scheduled monitor
   hosting profiles with the chosen policy. The direct-Pages check rejects
   a proxied response. Preserve the Pages custom domain and HTTPS fallback.
   Revert on TLS, first-party integrity, framing, caching or indexing drift.

### Historical canonical-domain result (September 3, 2026)

**Run date:** September 3, 2026
**Base:** `https://overkillhill.com`
**Expected deployed commit:** `860467f004ea88057e02764fd36a5ffc36cfa52b`
**Evidence:** `assets/audit/live-edge-report-2026-09-03.json`
**Result:** **PARTIAL — accepted direct GitHub Pages strategy; policy headers remain blocked**

The verifier reached the canonical domain with no blocked content-availability requests. The
live release manifest is reachable and identifies commit
`860467f004ea88057e02764fd36a5ffc36cfa52b`. Its SHA-256 values match both the
served `/sitemap.xml` and `/assets/data/search-index.json`, and those files
match the validated release checkout. The sitemap routes, noindex boundary, and
fingerprinted shared assets also passed.

DNS still resolves `overkillhill.com` directly to GitHub Pages
(`185.199.108.153` through `185.199.111.153`, plus GitHub's IPv6 addresses).
The live response identifies `server: GitHub.com`, includes GitHub/Fastly
markers, and returns `Cache-Control: max-age=600`. GitHub Pages does not read
the repository `_headers` file, so the declared security headers and cache
policies are reported as `BLOCKED`, not as policy passes. The current evidence
is therefore `PARTIAL`, not `PASS` and not a claim that the `_headers` contract
is enforced.

### Accepted direct GitHub Pages strategy

For the current release, direct GitHub Pages is the explicitly accepted
hosting strategy for this canonical static site. The acceptance is limited to
the evidence GitHub Pages can provide: route availability, robots boundaries,
generated-artifact integrity, release-manifest binding, and content-fingerprint
integrity. It does not waive the security or cache requirements in `_headers`.

The verifier's `--hosting github-pages` mode proves that the request path is
still direct GitHub Pages, records omitted security headers as `WARN` and
hosting-controlled cache checks as `BLOCKED`, and returns `PARTIAL` when no
deterministic checks fail. It returns
`FAILED` for a real route, artifact, manifest, fingerprint, or hosting-path
failure. Scheduled monitoring uses this mode with `--accept-blocked`, so a
known hosting limitation is visible as `PARTIAL` while real drift still fails
the workflow.

To enforce the full `_headers` contract later, proxy the custom domain through
an authorized edge that can emit response headers and override the origin cache
policy, then rerun the verifier in its default `strict` mode. Until that
happens, do not describe the production site as enforcing the `_headers`
security or cache policy.

### Historical DNS and edge-path follow-up (September 3, 2026)

**Checked:** September 3, 2026
**Evidence:** live DNS resolution and HTTPS response headers from the canonical domain

The follow-up check resolved `overkillhill.com` directly to GitHub Pages addresses
(`185.199.108.153` through `185.199.111.153`, plus GitHub's IPv6 addresses).
`www.overkillhill.com` resolved through the `okhp3.github.io` alias. HTTPS responses
identified `server: GitHub.com`, included GitHub/Fastly cache markers, and continued
to return `Cache-Control: max-age=600`. No Cloudflare edge marker or the headers
declared in `_headers` was present.

This confirmed that the canonical hostname was reaching GitHub Pages at that check
directly rather than a Cloudflare-proxied edge. No Cloudflare zone or Transform
Rules control is available through the approved workspace access path, so no
edge configuration was changed. The accepted direct-Pages strategy and its
limits are recorded above. Re-run the verifier in `strict` mode after any
future edge change before claiming production enforcement.

## Scheduled production drift monitor

The same workflow runs a read-only check against the canonical production
origin every six hours and on manual dispatch. It does not assume that the
latest GitHub commit is already published, so scheduled monitoring checks the
production edge's routes, generated artifacts, security headers, cache
policies, fingerprints, and the release manifest without `--expected-commit`.
In that mode the manifest's artifact hashes are compared with the live
artifact bytes, while the verifier does not compare those bytes with the
newest checkout.

Each run uploads `live-edge-monitor-<run-id>` as evidence for 30 days. A
`FAILED` report fails the monitor and identifies deterministic policy or
content drift. A `PARTIAL` report records blocked network checks, keeps the
report available, and emits a warning instead of calling an external outage a
policy regression. A missing or malformed report also fails the monitor.

## Production edge requirement

GitHub Pages does not read `_headers`. Under the accepted direct-Pages
strategy, GitHub Pages remains the origin and serves the repository contents
with its native cache behavior; the verifier records the unfulfilled header
and cache controls as `BLOCKED`. The full contract still requires a configured
edge proxy to emit the security headers and replace the origin's default
`Cache-Control: max-age=600`.

For the accepted direct-Pages strategy, confirm the hosting-path check, release
manifest, artifact hashes, routes, and fingerprints, then run the verifier
against `https://overkillhill.com` with `--hosting github-pages
--accept-blocked`. For full edge enforcement, confirm that the production DNS
record is proxied and run the verifier without `--hosting github-pages`.
