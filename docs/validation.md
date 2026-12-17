# Validation record for v0.1.0 preview

Authoring environment: Python 3.13.5, Linux. Results are local development results, not GitHub Actions results.

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -v` | 13 tests passed (including all five reference solutions, stale verification, policy denial, persistence, mock sequence, dashboard and MCP stdio) |
| Build wheel with `pip wheel . --no-build-isolation --no-deps` | Passed |
| Install wheel in fresh venv using `pip install --no-index` | Passed |
| Run installed CLI outside source directory | Passed |
| Interactive checkout scenario: repair, verify HTTP, submit | 30/30 simulated points |
| Generate local HTML dashboard | Passed |
| Live safety preconditions | Unit tests passed |
| Actual kind runtime / GitHub Actions / native agent discovery / Ollama inference | Not run; Docker, kind, kubectl, Ollama and client hosts unavailable in authoring environment |

Reproduce core validation with `make test` or the unittest command above. The manual `.github/workflows/live-smoke.yaml` checks actual broken and repaired states and removes the owned lab; runner prerequisites must exist. It has not yet run. CI workflows are configurations, not successful run claims. Simulated results never imply live Kubernetes execution. No public repository has been published.
