---
name: "review-gate"
description: "Implement's gate. Run the auto-fix arm, then the checks in short-circuit order, then one independent review in a fresh session; the author makes at most one fix pass, the checks rerun, and the run stops for the human with each finding marked fixed or open."
consumed_by: ["orchestrator"]
canonical_for: "the gate after Implement: order, policy, stopping conditions"
profile: agnostic
---

# review-gate (Implement's gate)

The gate between a ticket's diff and the human. It runs no check and holds no rubric of its own: the
checks are specified under [`checks/`](../../checks/README.md), the review's rubric is
[`graders/review.md`](../../graders/review.md), and the commands, thresholds and rubrics come from the
**active profile** (resolved per [`profiles/CONTRACT.md`](../../profiles/CONTRACT.md#active-profile-resolution)).

## The sequence

```
implement → [ auto-fix arm ] → [ checks, in order, short-circuit ]
          → [ one independent review — fresh session, author ≠ reviewer ]
          → findings? → [ ONE fix pass by the author ] → [ checks rerun ]
          → stop: handoff to the human (each finding fixed or open)
```

1. **Auto-fix arm.** codemod-lite (`ruff --fix`, `ruff format`, `eslint --fix`) and the profile's
   codemods ([`codemods/`](../../codemods/README.md)) run first, so mechanical drift is fixed by a script
   before any check reports it.
2. **Checks.** Every check of the active profile's `check-commands.md`, in the order
   [`checks/README.md`](../../checks/README.md#the-deterministic-tier-in-order) fixes, stopping at the
   first red. A check the domain does not run is declared n/a there. The author makes one fix attempt on
   a red check and reruns the checks. The review starts only when every check is green; a check still
   red after that attempt stops the run without a review.
3. **One independent review.** A session that did not write the diff, with fresh context and read-only
   access, applies [`graders/review.md`](../../graders/review.md): the feature, drift, docs-currency and
   simplicity lenses, then any lens unit the profile or overlay ships. It reports every finding in one
   pass.
4. **At most one fix pass.** When the review has findings, the author addresses them in one pass and the
   checks rerun. The review is not run again.
5. **Stop for the human.** The handoff lists every defect found before it, each with the layer that
   caught it (see Handoff format), every review finding as fixed (with the change) or open (with the
   reason), the final check results, and anything the author could not run.
6. **On reopen, append the acceptance entry.** When the human reopens the ticket, the reopen note is
   appended to that ticket's handoff as an `acceptance` entry with its `should have been caught by`
   field (see Handoff format). The author drafts the field from the note; the human may correct it. The
   next gate run on the reopened ticket starts from the handoff with that entry and carries it forward
   in its own handoff, so the entry stays on the ticket until it is accepted.

## Rules

- **Author ≠ reviewer.** The session that wrote the diff does not review it. The reviewer has no access
  to the author's conversation. A check has no author and needs no such rule.
- **One review, one fix pass.** There is no re-review after the fix pass and no loop until green. A
  finding the fix pass did not resolve goes to the human as open.
- **Checks before the review.** The review does not spend a session on a diff that fails a check.

## Gate policy — what blocks

- A red check blocks: the ticket is not handed off as done while a check is red. A check the author
  cannot make green, after the attempt before the review or after the fix pass, is reported red in the
  handoff.
- A review finding does not block the handoff. The author fixes what it can in its one pass; the human
  decides on each open finding.
- The human's acceptance is the last step. Green checks and a review with no open finding are evidence
  for that decision, not the decision.

## Handoff format

Each defect the gate found is listed with the layer that caught it:

| Caught by | Recorded as |
|---|---|
| a check | the check's name, from the profile's `check-commands.md` (a red check, or a check the fix pass turned green) |
| the review | the lens: feature, drift, docs-currency, simplicity, or the profile's lens unit |
| human acceptance | the human's reopen note or open finding, appended to the handoff at step 6 when the ticket is reopened, with the field below |

A defect caught at human acceptance passed every earlier layer. Its entry also states which rule
should have caught it:

- `existing rule: <check or rubric row>` — the rule exists and did not fire; the entry says why.
- `new rule: <proposed check, rubric row or guide line>` — no rule covers it.
- `none: product decision` — the defect is a choice the human made differently, not a missed rule.

Acceptance is the human's verification of the verifiers: the human does not re-check what a check or
the review already covered, and reads the handoff's layer column to see which layers ran.

Format of one entry:

```
<defect> — caught by: check <name> | review <lens> | acceptance
  (acceptance only) should have been caught by: existing rule <id> | new rule <proposal> | none: product decision
```

## Composition — how the layers combine

The gate composes, in order:
1. **agnostic** checks and the review rubric (`checks/`, `graders/review.md`) — always;
2. **active domain profile** — its `check-commands.md` rows, its `rubrics`, and any lens units under
   `profiles/<domain>/graders/`;
3. **optional personal overlay** — its additional rubric rows and forbids, and any lens units under
   `profiles/personal/<name>/graders/`.

Rubrics, forbids and lens units union. On conflict the stricter rule wins; a personal overlay can only
tighten.

## Stopping conditions

- A check still red after the author's attempt before the review → handoff with the check reported
  red and no review.
- Every check green and the review has no finding → handoff.
- Every check green after the fix pass → handoff, with each finding fixed or open.
- A check still red after the fix pass → handoff with the check reported red.
- The human reopens the ticket → the reopen note is appended to the handoff as an `acceptance` entry
  (step 6); the next run's handoff carries it forward.

## Promote repeated feedback

A finding that recurs across tickets is a missing check or guide. Defects caught at human acceptance
whose entry says `new rule` or `existing rule` are the candidates; two of the same kind are enough to
propose the check or guide line. When it is mechanical, add a
`--forbid` row, a codemod or a check row to the profile; when it is judgment, add a line to the
profile's `rubrics` or conventions. A new control is added for a failure that has occurred, not for one
that might.

## Profile hooks

A profile supplies (the full list: [`profiles/CONTRACT.md`](../../profiles/CONTRACT.md)):
- **`check_commands`** — one row per check this domain runs, with command, threshold and allowlist
  (`check-commands.md`); n/a rows say why.
- **`rubrics`** — what each review lens points at: the acceptance criterion (feature), the design
  catalog and conventions (drift), the living-docs set (docs-currency), the ticket scope and declared
  choice-points (simplicity).
- **`verify_means`** and **`false_green_traps`** — how "done" is proven in this domain, and where a check
  passes while the behaviour is broken.

## Worked example (`generic-saas` — the multi-tenant isolation ticket)

```
Implement — T5 "Enforce tenant isolation on /projects"
acceptance: A's token GET /projects/{B_id} → 404; no tenant-B row ever serializes.
hook: tenant-scoped-query-guard

Checks (short-circuit)
  ✓ type-check   ✓ lint
  ✗ tests — integration test `test_cross_tenant_404` fails: returns 200 + B's row.
  → the author scopes the query by tenant; checks rerun:
  ✓ type-check ✓ lint ✓ tests ✓ smoke

Review (fresh session, author ≠ reviewer)
  feature       ✓ criterion met: the cross-tenant assertions pass with fresh output.
  drift         ✗ the guard is applied on GET but missing on PATCH /projects/{id};
                  tenant-scoped-query-guard scopes every read and write.
  docs-currency ✗ current-state.md still says "isolation: TODO"; no decision record for
                  the app-layer-vs-RLS choice.
  simplicity    ✗ a `TenantContext` class with 4 methods, 1 used; the hook names a query guard.

Fix pass (one)
  guard added on PATCH and DELETE; current-state.md updated; decision record 0002 written;
  TenantContext removed. Checks rerun: all green.

Handoff
  tests: cross-tenant read returned 200 — caught by: check tests — fixed
  drift: guard missing on PATCH — caught by: review drift — fixed
  docs-currency: current-state.md stale, no decision record — caught by: review docs-currency — fixed
  simplicity: unused TenantContext — caught by: review simplicity — fixed
  Summary: drift — fixed · docs-currency — fixed · simplicity — fixed. No open finding.
  The human runs the cross-tenant scenario and accepts or reopens the ticket.

Reopened — the human: "the PATCH guard returns 404 for a missing row but 403 for another tenant's row,
which reveals that the row exists"
  appended to the handoff:
  PATCH /projects/{id} answers 403 for another tenant's row — caught by: acceptance
    should have been caught by: new rule: drift row "a cross-tenant request answers as a missing row"
  The next gate run carries this entry forward in its handoff.
```
