# Validation

## v0.1.0 preview

Core validation results for commit [de47168](https://github.com/Akshat-kay/CKA_Mock_drill/commit/de47168b3312092a5b8fd52ef23452e615f881b0):

| Check | Result |
|---|---|
| Windows, Python 3.13.7 | 13/13 tests passed |
| Linux, Python 3.13.5 (development) | 13/13 tests passed |
| GitHub Actions, Python 3.10 | Passed: unit tests, package installation, CLI smoke |
| GitHub Actions, Python 3.12 | Passed: unit tests, package installation, CLI smoke |
| GitHub Actions, Python 3.13 | Passed: unit tests, package installation, CLI smoke |
| Wheel build and installation in a fresh environment | Passed in development |
| Simulated Service recovery and dashboard generation | Passed in development |
| Live kind integration | Pending; initial workflow failed before jobs were recorded |
| Native agent compatibility and Ollama inference | Pending |

[Core CI results](https://github.com/Akshat-kay/CKA_Mock_drill/actions/runs/49984912793) · [Initial live workflow result](https://github.com/Akshat-kay/CKA_Mock_drill/actions/runs/49984906423)

## Reproduce validation

```sh
python -m unittest discover -s tests -v
python -m kubedrill list
```

The unit suite includes reference solutions across the five domains, partial-credit and negative cases, persistence, stale connectivity evidence, mock progression, MCP stdio and live-lab safety preconditions. Some tests deliberately produce incomplete scores and rejected commands; the final unittest summary determines success.

The live smoke workflow is manually triggered and requires Docker, kind and kubectl. Simulator results do not establish live Kubernetes behavior. This release is a preview, not comprehensive exam coverage.
