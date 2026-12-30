# Browser labs and handbook

This directory builds the site at <https://tatar-ncf.github.io/tatarnetes/>: the handbook, rendered from the README and `docs/`, and five exercises with `ayda` and the change freeze that run in the browser. The Cozystack applications in `marketplace/` serve the same files.

| Part | What it is |
|---|---|
| `shell/` | A shell that runs the scripts of `bin/` and `lib/` unchanged, in memory. A test runs the same commands in bash and compares every byte. |
| `cluster/` | A simulated cluster with a `kubectl`. Each change goes as an `AdmissionReview` to the handler of the package `freeze`, the one the webhook image runs. `kubectl explain` prints what kubectl 1.38 prints; `cluster/testdata` holds the real output. |
| `course/` | The exercises: the starting state, the steps, and a check that reads the state of the cluster. `course_test.go` lists right and wrong answers. |
| `cmd/labwasm/`, `web/labs/` | The page. |
| `cmd/site/` | The builder of the site. |
| `e2e/` | The same exercises in a headless browser. |

`make test` runs the Go tests, `make site` writes `_site/` in the root of the repository, and `make e2e` builds the site and opens it with Playwright.

`cluster/schema.json` is the part of a Kubernetes 1.38 OpenAPI document that the exercises need. `hack/trim-openapi.py` makes it from the output of `kubectl get --raw /openapi/v3/api/v1` and `/openapi/v3/apis/apps/v1`.

The module is separate from the one in the root, so the freeze image keeps having no dependencies.
