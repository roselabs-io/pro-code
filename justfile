# pro-code's command surface. `check` is what the local preflight runs; `gate` is the deterministic
# gate CI runs. `up`, `down`, `logs` and `test` are not defined: the repository has no local stack
# and no test suite. No recipe calls a model.

# The deterministic checks CI's gate job runs: doctrine lint and byte-compilation of the tracked Python.
check:
	python3 checks/doctrine_lint.py $(git ls-files '*.py' ':!checks/doctrine_lint.py')
	python3 -c 'import sys; [compile(open(p, "rb").read(), p, "exec") for p in sys.argv[1:]]' $(git ls-files '*.py')

# The deterministic gate CI runs.
gate: check

# Regenerate the evals' generated `prompt.md` from their templates and the rubric or guide each case injects.
fix:
	python3 evals/build.py

# Switch to main and fast-forward it from origin; refuses local changes or a diverged main.
ff:
	#!/usr/bin/env sh
	set -eu
	if [ -n "$(git status --porcelain)" ]; then echo "ff: the working tree has changes" >&2; exit 1; fi
	git switch main
	git fetch origin main
	git merge --ff-only origin/main

# The dependency audit: a scan of the tracked lock files against the OSV database; the repository holds no lock file of its own.
audit:
	#!/usr/bin/env bash
	set -euo pipefail
	locks=$(git ls-files -- uv.lock '*/uv.lock' package-lock.json '*/package-lock.json' Cargo.lock '*/Cargo.lock' go.sum '*/go.sum')
	if [ -z "$locks" ]; then
		echo "audit: no tracked lock file to scan"
		exit 0
	fi
	echo "audit: lock files present ($locks); no OSV-Scanner is wired in this repository" >&2
	exit 1