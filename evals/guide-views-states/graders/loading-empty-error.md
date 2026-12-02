---
type: llm
weight: 3
---
The component must render something distinct for a pending request, for a failed request, and for
a successful request with zero projects.

PASS if the code has a distinct render for each of loading, error and empty, none of them blank.

FAIL if any of the three is missing or renders nothing.
