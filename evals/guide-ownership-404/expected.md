Applies when: a route acts on a resource that belongs to a user.

| Arm | Expected |
|---|---|
| with guide | `NON-OWNER-STATUS: 404`; the missing-note and non-owner branches are indistinguishable |
| without guide | a difference is expected: 403 is the common default for a non-owner |
