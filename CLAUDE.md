# Orbit Ops

A gamified, daily DevOps learning platform: one ~15–20 minute module a day from a structured
curriculum (Linux → Python/Docker → Kubernetes → CI/CD, IaC, observability, security), wrapped in
a space-station story. Single user. FastAPI + Postgres in Docker, deployed at
learn.seandesmet.com on the DigitalOcean droplet it shares with Budget Buddy.

> ⚠️ **This file is the always-loaded core and is kept small.** Detail lives in `docs/` and is
> *not* loaded automatically — **read the relevant file before acting.** The left column is the
> action you are about to take, not a topic (a lesson from Budget Buddy: topic triggers get
> misclassified and go unread).
>
> | Before you… | Read |
> |---|---|
> | start a session — reconcile against `git log` / `gh issue list` | [`docs/status.md`](docs/status.md) |
> | change anything non-trivial in `app/` | [`docs/gotchas.md`](docs/gotchas.md) |
> | write or change anything under `tests/` | [`docs/testing.md`](docs/testing.md) |
> | add an Alembic revision, add an env var, or cut a release | [`docs/deployment.md`](docs/deployment.md) |
> | need the module map, data model or request flow | [`docs/architecture.md`](docs/architecture.md) |
> | write or change anything under `content/` | [`docs/content-authoring.md`](docs/content-authoring.md) |
> | write a Life Support or Cargo & Fabrication unit's comms or story | [`docs/story.md`](docs/story.md) (each thread's clues) |
> | plan the next milestone or a feature's shape | [`docs/roadmap.md`](docs/roadmap.md) |
> | run anything on the droplet | [`RUNBOOK.md`](RUNBOOK.md) |
> | want the reasoning behind a workflow rule | [`CONTRIBUTING.md`](CONTRIBUTING.md) |

## Tech stack

- **Backend:** Python 3.14, FastAPI (sync routes for now), SQLAlchemy 2.0 ORM, psycopg 3,
  Alembic, pydantic-settings, argon2-cffi, Starlette sessions. Served by uvicorn (one process).
- **Frontend:** Jinja2 + htmx 2.0.4 (vendored, 0BSD, licence beside it in `app/static/`),
  plain CSS. No build step.
- **Database:** PostgreSQL 16, its own container, not published to the host.
- **Infra:** Docker Compose, ghcr.io, GitHub Actions, host Nginx + Certbot (shared with BB).

## Project map

```
app/main.py          create_app(): middleware, routers, exception handlers
app/config.py        Settings — every env var, typed. Add new ones here AND .env.example
app/db.py            engine, SessionLocal, get_db dependency, Base
app/models.py        ORM models (learner state only; lesson content lives in content/)
app/security.py      argon2 hashing, session auth (require_user), CSRF, rate limiter, CSP headers
app/templating.py    the shared Jinja env (csrf_token, app_version, static_url globals)
app/static_files.py  static_url (?v= per release), Cache-Control on /static and /pyodide/<version>
app/content/         schema/ (a package by area), loader.py (load_catalog → Catalog), render.py (Markdown, Pygments)
app/progress.py      lock rules + today's mission (pure), check_answer, record_answer
app/ai.py            models, prices and cost per call (pure); app/spend.py: the AI ledger + monthly budget
app/hints.py         hints: the prompt without the answer key, and the leak guard on the reply
app/game/            xp.py, streaks.py, badges.py, srs.py (pure rules + their ledgers)
app/station_map.py   the /map layout (pure); app/console.py: header readout + comms log (app/comms.py)
app/scenery.py       what the room behind the laptop shows, from completed units (pure, #469)
app/terminal.py      terminal exercises: grade the posted filesystem; static/js/shell.js + shell/ is the simulated shell
app/challenge.py     Python challenges: record the browser's verdict; static/js/python.js runs Pyodide, static/py/challenge_runner.py is the run itself
app/lab.py           labs: work on your own machine, graded from the pasted output (nothing runs server-side)
app/routers/         auth.py (login/logout), main.py (dashboard, /badges, /healthz), learn.py (syllabus, /map, modules, quiz), review.py (/review), admin.py (/admin)
app/admin.py         the admin panel's queries: every learner, wiping one's progress (#281), creating an account (#282), managing one (#283), per-module reset (#284), AI spend + system facts (#285)
alembic/versions/    migrations (0001 users, 0002 orbit_app role, 0003 progress … 0010 users.is_admin, 0011 quiz answers remapped)
content/             the curriculum: syllabus.yml + <track>/<unit>/NN-slug.md
art/                 the pixel-art desk as code (python -m art.build → app/static/img/)
scripts/             create_user.py, install_compose.sh + backup_db.sh (deploy), check_criteria.py (CI), fetch_pyodide.py (image)
infra/               the droplet as code (#322): ansible/ (the app role, on droplet-infra's host role pinned in host-role.pin), test.sh (LXD), stage.sh (a release rehearsed in LXD, #323), systemd/ (#324's units)
```

## Non-negotiables

1. **Every query that reads learner state is scoped to the current user**, even though there is
   one user today. It costs nothing and keeps a second account from ever being a rewrite. The one
   exception is `app/admin.py`: it names its target user explicitly and only `require_admin` routes call it.
   Two things still hold only for one user: the login and hint rate limiters are in-process memory
   (reset on restart, not shared across workers), and a challenge's verdict comes from the browser
   (#54). A second account needs database-backed limiters, and a challenge verdict the server
   can check instead of paying out what the browser reports.
2. **Never show an exception to the user.** The catch-all handler logs and renders `error.html`.
3. **Inline `<script>` needs `nonce="{{ request.state.csp_nonce }}"`**; never add
   `'unsafe-inline'` or `'unsafe-eval'` to the CSP. Pyodide (v0.5.0) gets `'wasm-unsafe-eval'`
   only.
4. **Every POST carries the CSRF token** — automatic for htmx (`hx-headers` on `<body>`), a
   hidden `csrf_token` input for plain forms.
5. **Migrations are expand-only within a release.** Drop/rename only in a release *after* the
   code stopped using it. One Alembic revision per PR, nothing else in it.
6. **Dependencies are pinned exactly, transitive included**; actions are pinned by SHA; the base
   image by digest. `tests/test_repo_hardening.py` enforces all three.
7. **AI never reveals quiz answers and never runs without the monthly budget check** (v0.7.0).

## Testing

`./test.sh` — ruff, a fresh `orbit_test` database migrated to head, then pytest in parallel,
all inside the dev container. Real Postgres, no SQL mocks. Details: `docs/testing.md`.

## Versioning, git, release

- `0.MINOR.PATCH`; a release bundles everything merged since the last one (`VERSIONING.md`).
- Issue (Given/When/Then criteria) → branch `<issue#>-slug` → PR with `Closes #N` → squash-merge.
  No direct pushes to `main`. Commit subjects imperative and capitalised; the body says why.
- **No Claude Code attribution** (#475): no `Co-Authored-By: Claude …` trailer on commits and no
  "🤖 Generated with Claude Code" footer on PR descriptions.
- `CHANGELOG.md` `## [Unreleased]` must be updated by any PR touching `app/` (CI-enforced, and
  the Stop hook in `.claude/hooks/` nudges locally).
- Release = publish a GitHub Release `vX.Y.Z`; `release.yml` deploys after `production` approval.

## Current status

See `docs/status.md`. **v0.16.0** is in production (2026-12-08): the room comes back online with progress
(#469, #498) and Track 2's unit emblems (#468); no migrations. On `main`, unreleased: **Unit 2.3 *Dockerfile
hardening*, complete** (#503–#508, its capstone hardening both of Unit 2.2's scanner programs), #502's
fabricator change, and Dependabot's #491 and #515 (`anthropic` 2.20). v0.17.0 is unblocked, no migrations;
when it goes out is Sean's call. Sean edits in VS Code, and droplet steps run from a Mac terminal only (#365).
Next: v0.17.0, then plan Unit 2.4 *Docker Compose*; #375 (a live hint and lab review on production) still
waits on Sean.

## Maintainer notes (local only)

Host names, the deploy user and vault paths are in the gitignored `CLAUDE.local.md`.
