---
consumed_by: ["build", "review"]
canonical_for: "`generic-saas` stack, conventions, forbids, false-green traps"
profile: generic-saas
---

# Profile — `generic-saas` · Implement

Domain: a CRUD SaaS backend — **Python + FastAPI, API-only**. Completes the trio with `frame-profile.md` and `plan-profile.md`.

This is the domain where **both** guides *and* checks are deterministic — schema-as-code → CRUD → validate — so it's the cleanest possible showcase for review-gate.

> **This profile mandates** (its opinionated subset of the menu): a **codemod** (boundary-dependency enforcement across handlers), the **logs check**, an **integration test per endpoint**, and the `no-print` / `no-bare-except` special-lint.
> **It skips**: the **browser check** + **e2e** (API-only, `has_ui` false → declared n/a), and the `config-driven-thresholds` / `severity-constant` lints (that's the telemetry profile's opinion, not this one).

## Stack + layout

- **Framework:** Python + **FastAPI** (ASGI); served with `uvicorn`.
- **Env / runner:** **poetry** (`poetry install`); no task-runner — the checks run via `poetry run`.
- **Python:** ≥ 3.12.
- **Layout:** `app/` (the service), `tests/`, `codemods/`; docs in `docs/`.
- **Lint / format:** `ruff` — `line-length = 90`, rules `E, F, I, B`; `extend-immutable-calls` for FastAPI
  DI (`fastapi.Depends`, `Query`, `Header`, `Path`, `Body`, `Security`, …) so `B008` doesn't fire on
  route-default `Depends()`. *(Promoted from the cold run — B vs FastAPI clashed unresolved.)*
- **Tests:** `pytest` (`pythonpath = ["."]`, `testpaths = ["tests"]`), driven through FastAPI's `TestClient`.
- **Auth (when present):** a signed bearer token resolved to a `Caller`. The token library + signing algorithm are a **build choice** — the assumptions ledger surfaces them.

> These are the profile's **declared choice-points** — fixed here so they're not silent. Any build choice *not* covered here (or by the Conventions below) goes in `docs/assumptions.md` with a disposition, so a default the agent reached for is visible, not buried.

## Checks

Commands, thresholds, and allowlists live in this profile's [`check-commands.md`](check-commands.md) — the
file the checks read directly (the active-profile handshake). This profile **runs**: lint · tests ·
type-check (advisory) · doctrine-lint · special-lint · codemod-check · **security** · **coverage** ·
**deps** · logs · **smoke** (`deploys: false` — the boot floor). It declares **schema-validation**,
**browser/e2e**, and **infra** *n/a* (pydantic validates at runtime; API-only; nothing to build and boot). See `check-commands.md` for the commands + the n/a rationale.

## Rubrics (the review's lenses — what each points at)

- **feature / spec** → the ticket's acceptance criterion. Does the diff satisfy the assertion, not a proxy?
- **pattern / drift** → the design catalog (`plan-profile.md`) hooks on the ticket + the conventions below. Was every hook applied where the shape says (e.g. `tenant-scoped-query-guard` on **every** verb, deny-by-default)?
- **docs-currency** → the living-docs set below. Backlog pruned + forward-only, current-state fresh, a decision record for any new decision, open-questions flipped.
- **simplicity** → the ticket's criterion + hooks + the Stack choice-points above. Always in scope here: the per-endpoint test matrix and the structured log event. Anything else the diff adds traces to a source or is removed / split to a ticket.

## Full-coverage machinery (guides + checks this profile wires)

- **LSP (guide):** `mypy` / `pyright` (Python) — consult types/refs while authoring. Advisory (`mypy app/`), not a gate step in this slice.
- **Environment + CLIs (guide):** **poetry** for deps/venv (`poetry install`). No task-runner in this profile — the checks run directly via `poetry run` (the example README lists them). *(The env tool and whether to ship a `justfile` are a profile choice: this profile picks poetry + no justfile; `edge-telemetry` picks uv + a justfile.)*
- **Codemods (auto-fix arm):** codemod-lite = `ruff check --fix . && ruff format .` every gate; one genuine **libcst** codemod per build enforcing a boundary convention across handlers (e.g. every route depends on `get_caller`). See the example's `codemods/`.
- **Logs check:** structured events per `doc-patterns/harness/log-taxonomy.md` — `HANDLER_RAN`, `CROSS_TENANT_DENIED{workspace,target}`. The logs check asserts `CROSS_TENANT_DENIED` fired on a cross-tenant attempt (isolation proven from the *trace*, not the 404 alone).
- **Browser check:** n/a — this profile is API-only (`has_ui: false`), no rendered surface.

## Doctrines this profile mandates

- **Comment doctrine** (`doc-patterns/doctrines/comment-doctrine.md`) — shared/universal. Enforced by `doctrine_lint.py` (regex-able subset) + the review's drift lens (judgment cases). `doctrine: allow` exempts the rare legit line (the LOG module's own `print`).
- **README doctrine** (`doc-patterns/doctrines/readme-doctrine.md`) — shared/universal. The service README carries a "Run it" section: set up the env (`poetry install`), run the checks, launch. Checked by the review's docs-currency lens.
- **Test posture** (`doc-patterns/doctrines/test-posture.md`) — this domain's opinion:
  - **An integration test per endpoint** — every route gets a test that drives the *real* request through the app (`TestClient`) and asserts the **effect** (a row changed, a field serialized), not the status.
  - **No e2e** — API-only slice, no frontend, so no browser/e2e layer is owed. Declared, not skipped.
  - Plus the floor: every test asserts; no silent skip; red-green on a fix.

## Special-lint (the domain forbids — `doctrine_lint.py --forbid`)

- **no `print(` in app code** — use the structured `LOG` event log (the logs check reads it). The log module itself is `doctrine: allow`. `enforced-by: doctrine-lint`
- **no bare `except:`** — catch a specific type. `enforced-by: doctrine-lint`

## Conventions (the rubric of the review's drift lens)

- **Enforce at the boundary, not the UI** — authz/isolation checks live server-side; the client is convenience only. `enforced-by: review:drift`
- **Auth fails closed** — a missing or invalid signing key **denies**; never a fallback to an unsigned / dev-open path (no dev-key fallback in the gated path). *(Promoted from the cold-run adversarial refutation.)* `enforced-by: security, review:drift`
- **No magic numbers** — limits/TTLs/page-sizes are named config, not literals. `enforced-by: review:drift`
- **Errors are typed + tiered** — a permission-denied returns the agreed status (404 for cross-tenant, not 403 that leaks existence); no bare 500s for expected failures. `enforced-by: review:drift`
- **Dependencies are locked and audited** — a manifest change carries its lockfile update, and the shipped tree has no critical vulnerability. `enforced-by: deps`
- **The app boots from its README command** — the launch command of the README's "Run it" section starts the process and it answers one request. `enforced-by: runtime-smoke`
- **Tests live with the ticket** — not "later." `enforced-by: coverage, review:feature`
- **Comment doctrine** — state what the code *is*; the why-not / history / ticket-ref belongs in the commit, never inline. `enforced-by: doctrine-lint, review:drift`

## verify_means + false-green traps

- **verify_means:** an automated test asserts the criterion against the dev stack or a mock, with fresh output this session — a test, not a person, confirms it.
- **false-green traps** (the `check-passes-but-behaviour-is-broken` class — the review's feature lens must probe past the status code):
  - **`200 ≠ the handler ran`** — a wrapper can return 200 while the inner logic 422'd or was skipped. Assert the *effect* (a row changed, a field serialized), not just the status.
  - **serialization omits a falsy field** — a `false`/`0`/`""` silently dropped from the response looks like "not returned." Assert the field's presence, not just truthiness.
  - **mock-green ≠ real-green** — a mocked dependency that always says yes hides the integration bug. The isolation test must hit the real query path.
  - **no red-green on a fix** — a regression test that was never seen to *fail first* proves nothing. Confirm it goes red without the fix.

## Living docs (the set of the review's docs-currency lens)

Kept current every ticket — the second artifact:
- `docs/backlog.md` — forward-only (shipped rows deleted; new work added).
- `docs/current-state.md` — what's built now.
- `docs/open-questions.md` — resolved flipped to `[decided]`; new assumptions `[open]`.
- `docs/decisions/NNNN-*.md` — a record per non-obvious call (template: `doc-patterns/living-docs/decision-record.md`).
- `docs/surfaces/<name>.md` — updated if reality diverged from Plan's sketch.
- `docs/assumptions.md` — the choices the build made that no input specified, each with a disposition (template: `doc-patterns/living-docs/assumptions.md`).

