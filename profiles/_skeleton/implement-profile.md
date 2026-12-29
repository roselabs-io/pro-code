---
consumed_by: ["build", "review"]
canonical_for: "`_skeleton` stack, conventions, forbids, false-green traps"
profile: _skeleton
---

# Profile — `{domain}` · Implement

Fill every `{TODO}`. *(must)* slots are gated by GATE-0. See [`../CONTRACT.md`](../CONTRACT.md).

## Stack + layout
{TODO: framework · env/runner · language version · layout · lint/format · tests — the declared
choice-points, fixed here so they're not silent.}

## Checks
Commands, thresholds, and allowlists live in this profile's [`check-commands.md`](check-commands.md) — a
separate file the checks read directly (the active-profile handshake). This section only names *which*
checks the domain runs; fill the commands in `check-commands.md`. The row names and order:
[`../../checks/README.md`](../../checks/README.md#the-deterministic-tier-in-order).
{TODO: the checks this domain mandates, or just point to check-commands.md.}

## Rubrics *(must — the review's lenses)*
- **feature / spec** → {TODO: the acceptance criterion}
- **pattern / drift** → {TODO: the design catalog hooks + the conventions below}
- **docs-currency** → {TODO: the living-docs set below}
- **simplicity** → {TODO: what "in scope" traces to — the ticket's criterion + hooks + the Stack choice-points above; any domain items always in scope}

## verify_means + false_green_traps *(must)*
- **verify_means:** {TODO: how "done" is proven in this domain}
- **false_green_traps:** {TODO: where "green" lies here — the check-passes-but-broken class}

## Conventions / forbids *(may — the rubric of the review's drift lens)*
{TODO: the domain's conventions + any `doctrine_lint --forbid` rules, or "none". One top-level bullet per
rule, ending with `` `enforced-by: <check row name or review:<lens>>` `` — see
[`../CONTRACT.md`](../CONTRACT.md#enforced-by--what-enforces-each-rule).}

## Codemods *(may)*
{TODO: the deterministic auto-fix transforms, or "none"}

## Doctrines *(may)*
{TODO: which `doc-patterns/doctrines/*` this domain mandates, or "shared only"}

## Living docs *(must — the set of the review's docs-currency lens)*
{TODO: the living-doc files kept current every ticket}
