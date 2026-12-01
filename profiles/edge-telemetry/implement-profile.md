---
consumed_by: ["build", "review"]
canonical_for: "`edge-telemetry` stack, conventions, forbids, false-green traps"
profile: edge-telemetry
---

# Profile — `edge-telemetry` · Implement

Domain: industrial edge telemetry monitoring + alerting. Completes the trio. Consumed by the unchanged `skills/implement` + `skills/review-gate`.

The hard-done requirement — **no missed critical alert** — is proven the way isolation was in `generic-saas`: by replaying recorded fixtures and asserting the exact alert output. The checks and the review, not confidence, certify it.

> **This profile mandates** (its opinionated subset — deliberately *different* from generic-saas): the **browser check** + an **e2e test** (it has a dashboard), **fixture-replay per rule** (fire + no-fire), the **logs check**, and the `severity-constant` special-lint.
> **It skips**: the **codemod** (this domain's drift is caught by the review's drift lens, not bulk transforms — so no `codemods/` here), and the `no-print` lint (the engine has no request handlers to police).

## Stack + layout

- **Framework:** a pure-Python rule engine + a **FastAPI** dashboard (a `/state` JSON endpoint + a served static HTML/JS view); served with `uvicorn`.
- **Env / runner:** **uv** (`uv sync`) + a `justfile` (`just gate`) whose recipes call `uv run`.
- **Python:** ≥ 3.12.
- **Layout:** `engine/` (the rules), `dashboard/` (the served view), `tests/`, `fixtures/` (recorded telemetry); docs in `docs/`.
- **Lint / format:** `ruff` — `line-length = 90`, rules `E, F, I, B`.
- **Tests:** `pytest` with a `browser` marker — `-m "not browser"` for fixture-replay, `-m browser` for the Playwright e2e. Playwright needs a one-time `playwright install chromium`.

> These are the profile's **declared choice-points** — fixed here so they're not silent. Any build choice *not* covered here (or by the Conventions below) goes in `docs/assumptions.md` with a disposition, so a default the agent reached for is visible, not buried.

## Checks

Commands, thresholds, and allowlists live in this profile's [`check-commands.md`](check-commands.md) — the
file the checks read directly (the active-profile handshake). This profile **runs**: lint · tests
(fixture-replay + e2e) · type-check (advisory) · doctrine-lint · special-lint · **security** · **coverage**
· **deps** · logs · browser. It declares **schema-validation** and **codemod** *n/a* (validated at ingest;
drift caught by the review's drift lens). See `check-commands.md` for the commands + the n/a rationale.

## Rubrics (the review's lenses — what each points at)

- **feature / spec** → the ticket's alert condition. Does the rule fire on the fire-fixture and stay silent on the no-fire fixture — exactly, at the right time and severity?
- **pattern / drift** → the design catalog (`plan-profile.md`) hooks + the conventions below. Was `staleness-watchdog` applied to every critical signal? Does every threshold carry hysteresis?
- **docs-currency** → the living-docs set below.
- **simplicity** → the ticket's alert condition + hooks + the Stack choice-points. Always in scope: the fire + no-fire fixture pair per rule. A rule engine generalized past the catalog's shapes is a finding.

## Full-coverage machinery (guides + checks this profile wires)

- **LSP (guide):** `mypy engine/` — types/refs while authoring. Advisory, not a gate step in this slice.
- **Environment + CLIs (guide):** **uv** for deps/venv (`uv sync`) + a `justfile` runner (`just gate`) whose recipes call `uv run`. Template: `doc-patterns/harness/justfile`. *(The env tool and runner are a profile choice: this profile picks uv + a justfile; `generic-saas` picks poetry + no justfile.)*
- **Codemods (auto-fix arm):** codemod-lite = `ruff check --fix . && ruff format .` every gate. (A semantic codemod is optional here; the domain's drift is caught more by the review's drift lens than by bulk transforms.)
- **Logs check:** structured events per `doc-patterns/harness/log-taxonomy.md` — `ALERT_RAISED{signal,severity}`, `ALERT_CLEARED`. The logs check replays a breach fixture and asserts `ALERT_RAISED{severity:critical}` fired (the *no-missed-critical* promise proven from the trace, not just the active-alert list).
- **Browser check (LIVE here):** `has_ui: true`. Playwright drives the running dashboard; **`visual_invariant`: a stale signal renders "— stale", never a number, and a CRITICAL row renders red.** The only check that catches a template rendering last-good over a stale flag while every API test stays green.

## Doctrines this profile mandates

- **Comment doctrine** (`doc-patterns/doctrines/comment-doctrine.md`) — shared/universal, enforced by `doctrine_lint.py` + the review's drift lens. `doctrine: allow` exempts the `Severity` enum definition (the one place the strings live).
- **README doctrine** (`doc-patterns/doctrines/readme-doctrine.md`) — shared/universal. The service README carries a "Run it" section: set up the env (`uv sync`), run `just gate`, launch (`just demo`). Checked by the review's docs-currency lens.
- **Test posture** (`doc-patterns/doctrines/test-posture.md`) — this domain's opinion:
  - **Fixture-replay per rule** — every alert rule owes a **fire** fixture and a **no-fire** fixture; a never-firing rule passes a no-alert-only test trivially.
  - **An e2e test, because there is a frontend** — the browser check drives the running dashboard and asserts the visual invariant. A UI-bearing profile *owes* this layer.
  - Plus the floor: every test asserts; no silent skip; red-green on a fix.

## Special-lint (the domain forbids — `doctrine_lint.py --forbid`)

- **no severity string literal** — `Severity.CRITICAL`, never `"critical"` (the `named-severity-constant` pattern, mechanically enforced). The enum definition is `doctrine: allow`. `enforced-by: doctrine-lint`
- *(no `no-print` rule — the engine has no request handlers; that's the SaaS profile's opinion.)*

## Conventions (the rubric of the review's drift lens)

- **Missing data is an alert, never nominal** — every safety-critical signal has a `staleness-watchdog`; a gap must fire, not read as "fine." `enforced-by: review:drift`
- **No bare thresholds** — every level rule carries hysteresis (fire at X, clear at X−h); a raw `>` that can flap is a finding. `enforced-by: review:drift`
- **Severities are named constants** — `Severity.CRITICAL`, not the string `"critical"` or a magic number. `enforced-by: doctrine-lint, review:drift`
- **Alerts are deduped** — a burst of one condition is one active alert with a count, not N. `enforced-by: review:feature`
- **Timestamps are explicit and out-of-order-tolerant** — a late earlier sample must not resurrect a cleared alert. `enforced-by: review:feature`
- **Comment doctrine** — state what the code *is*; why-not / history / ticket-ref belongs in the commit. `enforced-by: doctrine-lint, review:drift`

## verify_means + false-green traps

- **verify_means:** a fixture-replay test asserts the alert output — **both** a fire case and a no-fire case — with fresh output this session. A rule is "done" only when a recorded stream proves it fires *and* proves it stays quiet.
- **false-green traps** (the monitoring-specific lies a passing test can hide):
  - **a rule that never fires** — passes a no-alert-only test trivially. Every rule needs BOTH a fire fixture and a no-fire fixture, or the test proves nothing.
  - **missing data read as 0 / nominal** — the staleness trap: test an actual gap in the stream, not just in-range values.
  - **the fixture never actually breached** — assert the input genuinely crosses the threshold; a fire-test over non-breaching data is green and worthless.
  - **flapping miscounted** — feed a value oscillating across the line and assert **one** active alert (dedup + hysteresis), not N and not zero.
  - **out-of-order resurrection** — replay a late-arriving earlier sample after a clear and assert the alert stays cleared.

## Living docs (the set of the review's docs-currency lens)

Kept current every ticket — the second artifact:
- `docs/backlog.md` — forward-only.
- `docs/current-state.md` — what's built now.
- `docs/open-questions.md` — resolved flipped to `[decided]`; new assumptions `[open]`.
- `docs/decisions/NNNN-*.md` — a record per non-obvious call (template: `doc-patterns/living-docs/decision-record.md`).
- `docs/surfaces/<view>.md` + `docs/ui-sketches.md` — updated if reality diverged.
- `docs/assumptions.md` — the choices the build made that no input specified, each with a disposition (template: `doc-patterns/living-docs/assumptions.md`).
