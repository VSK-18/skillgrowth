# Security Policy

## Supported versions

skillgrowth is a single rolling release — there's no LTS or backport
policy. Security fixes land on `main` and go out in the next tagged
release. Only the latest release is supported; please upgrade before
reporting an issue that might already be fixed.

## Reporting a vulnerability

Please report security issues privately using [GitHub's private
vulnerability reporting](https://github.com/tkm112345/skillgrowth/security/advisories/new)
for this repository, rather than opening a public issue. If that isn't
available to you, open a regular [issue](https://github.com/tkm112345/skillgrowth/issues)
with as little sensitive detail as possible and ask to be contacted
privately.

Include what you'd include in any good bug report: the affected
version, steps to reproduce, and the impact you'd expect (e.g. what an
attacker could read, modify, or execute).

This is a single-maintainer project — there's no fixed SLA, but reports
are read and acknowledged as soon as possible.

## How the repository protects its build

- Every GitHub Action is pinned to a full commit SHA, and the repository
  only allows GitHub's own, verified-creator and a short list of named
  actions to run at all.
- Workflows get a read-only token by default, each job asks only for the
  permissions it needs, checkouts don't keep the token on disk, and no
  workflow uses `pull_request_target`. The repository has no Actions
  secrets; the only write token (`packages: write`) exists in the image
  publish job, which runs on `v*` tags that only the maintainer can push.
- Pull requests from outside contributors need the maintainer's approval
  before any workflow runs.
- Python dependencies are hash-pinned (`requirements.txt` is generated
  from `requirements.in`), npm installs from the lockfile with
  `--ignore-scripts`, and CI runs `pip-audit`, `npm audit`, CodeQL and
  gitleaks on every push and pull request.
- Pull requests also run GitHub's dependency review, which fails when a
  PR adds or upgrades a dependency with a known vulnerability.

## Scope

skillgrowth is meant to be run as a single-user, self-hosted instance
(see "Design choices" in `README.md`). Reports about the app's behavior
when deliberately exposed to multiple untrusted users, or about the
absence of authentication/multi-tenancy when the optional HTTP Basic
Auth gate (`SKILLGROWTH_BASIC_AUTH_*`, off by default — see README's
"Optional access gate") is left unset, are expected and out of scope —
that's a documented design choice, not a vulnerability. Reports about
things that go wrong even for the single trusted owner of an instance
(e.g. data exposure to that instance's own frontend, injection, path
traversal, unsafe file handling, or a way to bypass the Basic Auth gate
when it *is* configured) are in scope.
