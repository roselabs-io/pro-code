---
consumed_by: ["build", "review"]
canonical_for: "`saas-web` stack, conventions, forbids, false-green traps"
profile: saas-web
---

# Profile — `saas-web` · Implement

Domain: a **full-stack web SaaS** — FastAPI (async) + React/TS/MUI + async Postgres, deployed via Docker
Compose. Completes the trio with `frame-profile.md` and `plan-profile.md`.

The hard-done requirement — **no draft or unpublished resource is readable by a public request** — is
proven the way isolation was in `generic-saas`: by an integration test on the real query path **and** an
e2e test on the rendered surface, then read by the review. The checks and the review, not confidence,
certify it.

> **This profile mandates** (its opinionated subset — the union of the SaaS *and* UI opinions, plus deploy): a **codemod** (every protected router depends on `get_current_user`), the **logs check**, an **integration test per endpoint against a real Postgres**, the **browser check + an e2e test**, an **a11y check** (`axe`), **visual-regression snapshots**, and the **infra check** (`deploys: true`). The `no-print` / `no-bare-except` / `no-raw-color` / `no-create-all-in-app` special-lints.
> **It skips**: nothing agnostic — it's the fullest profile. `schema-validation` is declared n/a (pydantic + TS types validate at the edges).

## Stack + layout

- **Backend:** Python + **FastAPI** (ASGI, **async**); served with `uvicorn`. Layered: `app/api/` (routers, thin) → `app/services/` (logic) → `app/repositories/` (the only layer touching the DB session) → `app/models/` (SQLAlchemy) + `app/schemas/` (pydantic). `app/core/` holds config, the DB session factory, and security (JWT).
- **DB:** **Postgres 16**, **async SQLAlchemy 2.x + asyncpg**, **Alembic** migrations. One `AsyncSession` per request (a FastAPI dependency); **no `create_all` in the shipped path** — migrations only (dev-seed may create_all).
- **Auth:** **JWT bearer via FastAPI `Depends`** (`get_current_user`); **argon2** password hashing. Auth **fails closed** — a missing/invalid token or signing key denies; never a dev-open fallback in the gated path.
- **Frontend:** **React + TypeScript + Vite + MUI**; data via **React Query + axios**; **eslint + prettier**; **vitest** (unit) + **Playwright** (e2e). All styling through the **MUI theme + tokens** (`web/src/theme/`).
- **Env / runner:** **uv** (`uv sync`) for the backend + **pnpm** for the frontend, coordinated by a **`justfile`** (`just gate`, `just up`, `just e2e`) whose recipes call `uv run` / `pnpm`.
- **Python:** ≥ 3.12. **Node:** ≥ 20.
- **Lint / format:** `ruff` (backend — `line-length = 90`, rules `E, F, I, B`; `extend-immutable-calls` for FastAPI DI so `B008` doesn't fire on route-default `Depends()`); `eslint` + `prettier` (frontend).
- **Tests:** `pytest` with a **real Postgres** via **testcontainers** (a container per session — the integration tests hit the real async query path, not a mock) and a `browser` marker for the Playwright e2e (`-m "not browser"` unit/integration, `-m browser` e2e). Playwright needs a one-time `playwright install chromium`.
- **Infra:** Docker (multi-stage images for `api` and `web`) + **docker-compose** (`api · web · postgres · caddy`); **Caddy** for reverse-proxy + auto-TLS. Settings and secrets come from environment variables only, with no `.env` or `.env.example` file; the README's variable table names them, and secrets are supplied by the deploy target.

> These are the profile's **declared choice-points** — fixed here so they're not silent. Any build choice *not* covered here (or by the Conventions below) goes in `docs/assumptions.md` with a disposition.

## Checks

Commands, thresholds, and allowlists live in this profile's [`check-commands.md`](check-commands.md) — the file the checks read directly (the active-profile handshake). This profile **runs**: lint (backend + frontend) · tests (integration on real Postgres + unit + e2e) · type-check (advisory: `mypy` + `tsc`) · doctrine-lint · special-lint · codemod-check · **security** · **coverage** · **deps** · logs · **browser** · **a11y** · **visual-regression** · **infra**. It declares **schema-validation** *n/a* (pydantic + TS types validate at the edges). See `check-commands.md`.

## Rubrics (the review's lenses — what each points at)

- **feature / spec** → the ticket's acceptance criterion. Does the diff satisfy the assertion end-to-end — including the **negative** (the withheld thing is absent for an anonymous session), not a 200 proxy?
- **pattern / drift** → the design catalog (`plan-profile.md`) hooks + the conventions below, **including the styling discipline**. Was `owner-scoped-query-guard` applied to **every** verb, deny-by-default? Is styling theme-only, no raw hex? Plus the **undeclared-choice lens** (a library/pattern no input specified → `docs/assumptions.md`).
- **docs-currency** → the living-docs set below. Backlog pruned + forward-only, current-state fresh, a decision record for any new decision, open-questions flipped, UI sketches + surfaces current.
- **simplicity** → the ticket's criterion + hooks + the Stack choice-points. Always in scope: the per-endpoint matrix, the e2e negative, loading/empty/error states. An unrequested page, endpoint, or option is a finding.

## Full-coverage machinery (guides + checks this profile wires)

- **LSP (guide):** `mypy app/` (backend) + `tsc --noEmit` (frontend) — types/refs while authoring. Advisory, not a gate step this slice.
- **Environment + CLIs (guide):** **uv** (`uv sync`) + **pnpm** + a **`justfile`** (`just gate`) whose recipes call `uv run` / `pnpm`. Template: `doc-patterns/harness/justfile`.
- **Codemods (auto-fix arm):** codemod-lite = `ruff check --fix . && ruff format .` + `eslint --fix && prettier -w` every gate; one **libcst** codemod enforcing that **every protected route depends on `get_current_user`** (the boundary convention, across `app/api/`). See the example's `codemods/`.
- **Logs check:** structured events per `doc-patterns/harness/log-taxonomy.md` — `HANDLER_RAN`, `AUTH_DENIED{reason}`, `DRAFT_ACCESS_DENIED{post,requester}`. The logs check replays an anonymous request for a draft and asserts `DRAFT_ACCESS_DENIED` fired (the *no-draft-leak* promise proven from the trace, not the 404 alone).
- **Browser check (LIVE here):** `has_ui: true`. Playwright drives the running app; **`visual_invariant`: a draft never appears in the DOM for an anonymous session, and an author-only control (edit/delete) never renders for a reader.** The only check that catches a client rendering withheld content while every API test stays green.
- **Infra check (LIVE here):** `deploys: true`. `docker compose build` + bring the stack up + a smoke check (the API `/health` is 200, the web root serves, a migration ran) — "it builds and boots" is part of done. See [`../../checks/infra.md`](../../checks/infra.md).

## Doctrines this profile mandates

- **Comment doctrine** (`doc-patterns/doctrines/comment-doctrine.md`) — shared/universal, enforced by `doctrine_lint.py` + the review's drift lens.
- **README doctrine** (`doc-patterns/doctrines/readme-doctrine.md`) — the service README carries a "Run it" section: set up (`uv sync` · `pnpm install`), run `just gate`, launch (`just up`). Checked by the review's docs-currency lens.
- **Test posture** (`doc-patterns/doctrines/test-posture.md`) — this domain's opinion:
  - **An integration test per endpoint, against a real Postgres** — every route drives the *real* request through the app (async, testcontainers Postgres) and asserts the **effect** (a row changed, a field serialized, a draft *not* returned), not the status. Mocking the DB is a false green.
  - **An e2e test, because there is a frontend** — Playwright drives the running app and asserts the visual invariant *and its negative* (the draft/author-control is absent for the wrong viewer). A UI-bearing profile owes this layer.
  - Per-endpoint the matrix is: **happy · auth-required (401) · validation (422) · not-found (404) · ownership/visibility (a non-owner/anonymous request is withheld)**.
  - Plus the floor: every test asserts; no silent skip; red-green on a fix.

## Special-lint (the domain forbids — `doctrine_lint.py --forbid`)

- **no `print(` in app code** — use the structured `LOG` event log. The log module itself is `doctrine: allow`. `enforced-by: doctrine-lint`
- **no bare `except:`** — catch a specific type. `enforced-by: doctrine-lint`
- **no raw color / magic px in `web/src`** — style through the MUI theme + tokens, not inline hex or hard-coded pixels. The theme file is `doctrine: allow`. `enforced-by: doctrine-lint`
- **no `create_all(` in `app/`** — schema changes ship as Alembic migrations, not runtime table creation (dev-seed scripts are `doctrine: allow`). `enforced-by: doctrine-lint`
- **no DB *operations* (`session.execute/add/get/scalar/delete/flush/commit`) outside `app/repositories/`** — routers/services may *reference* the session type to thread it down, but must never query with it; a query above the repository is a layering breach. `enforced-by: doctrine-lint`

## Conventions (the rubric of the review's drift lens)

- **Layered, strictly** — routers parse/authorize/serialize; services hold logic; repositories own the DB session. No DB in a router/service; no logic in a repository. `enforced-by: doctrine-lint, review:drift`
- **Async all the way** — no sync DB driver or blocking call in the async request path; one `AsyncSession` per request, not leaked above the repository. `enforced-by: review:drift`
- **Enforce at the boundary, not the client** — authz/visibility checks live server-side; the React app is convenience only and must never be the thing that hides a draft. `enforced-by: browser, review:drift`
- **Auth fails closed** — a missing/invalid signing key or token **denies**; never a fallback to an unsigned/dev-open path. *(The generic-saas cold-run lesson, carried forward.)* `enforced-by: security, review:drift`
- **Deny-by-default on ownership** — an unscoped query returns nothing; a non-owner target is 404, not a 403 that leaks existence. `enforced-by: review:feature`
- **Migrations, not `create_all`** — every model change owes an Alembic migration; the shipped path never creates tables at runtime. `enforced-by: doctrine-lint, infra`
- **Styling is theme-only** — MUI components + theme tokens; no raw hex, no magic px, responsive, works in light **and** dark; state is not colour-only (a11y). *(The styling discipline — brand-agnostic; the actual theme is example content.)* `enforced-by: doctrine-lint, review:drift`
- **Errors are typed + tiered** — a permission-denied returns the chosen status (404 for a withheld resource); no bare 500s for expected failures. `enforced-by: review:drift`
- **Views render their states** — every fetching view handles loading · empty · error, not just the happy path. `enforced-by: browser`
- **No magic numbers** — limits/TTLs/page-sizes are named config, not literals. `enforced-by: review:drift`
- **Tests live with the ticket** — not "later." `enforced-by: coverage, review:feature`
- **Comment doctrine** — state what the code *is*; the why-not / history / ticket-ref belongs in the commit. `enforced-by: doctrine-lint, review:drift`

## verify_means + false-green traps

- **verify_means:** an **integration test on the real query path (real Postgres)** asserts the API effect, **and** a **Playwright e2e** asserts the rendered behaviour *and its negative*, with fresh output this session — a test, not a person, confirms it. For the deploy dimension, the **infra check** proves the stack builds and boots.
- **false-green traps** (the `check-passes-but-behaviour-is-broken` class the review's feature lens must probe past):
  - **mock-green ≠ real-green** — a mocked DB that always says yes hides the integration bug; the visibility test must hit the **real** async query path (testcontainers Postgres).
  - **`200 ≠ the handler ran`** — assert the *effect* (a row changed, a draft *absent* from the payload), not the status.
  - **happy-path-only** — an endpoint with no auth-denied / validation / not-found / non-owner case is under-tested; the per-endpoint matrix is the floor.
  - **e2e asserts the positive, not the negative** — a test that a *published* post renders says nothing about whether a **draft leaks**; assert the withheld thing is **absent** for the anonymous session.
  - **client renders what the API withheld** — the API returns only published, but a template/route bug renders a draft or an author-only control to a reader; the browser check is the only catch.
  - **serialization drops a falsy field** — a `false`/`0`/`""` silently missing looks like "not returned"; assert presence.
  - **no red-green on a fix** — a regression test never seen to fail first proves nothing.

## Living docs (the set of the review's docs-currency lens)

Kept current every ticket — the second artifact:
- `docs/backlog.md` — forward-only (shipped rows deleted; new work added).
- `docs/current-state.md` — what's built now.
- `docs/open-questions.md` — resolved flipped to `[decided]`; new assumptions `[open]`.
- `docs/decisions/NNNN-*.md` — a record per non-obvious call (template: `doc-patterns/living-docs/decision-record.md`).
- `docs/surfaces/<name>.md` + `docs/ui-sketches.md` — updated if reality diverged from Plan's sketch.
- `docs/assumptions.md` — the choices the build made that no input specified, each with a disposition (template: `doc-patterns/living-docs/assumptions.md`).
