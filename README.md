# KubeDrill

[![Core tests](https://github.com/Akshat-kay/CKA_Mock_drill/actions/workflows/ci.yaml/badge.svg)](https://github.com/Akshat-kay/CKA_Mock_drill/actions/workflows/ci.yaml)

**Offline Kubernetes troubleshooting practice for CKA candidates.**

KubeDrill is an open-source, local-first practice tool for the Certified Kubernetes Administrator (CKA) exam. It provides interactive terminal exercises, persistent simulated cluster state, rule-based assessment and local progress tracking.

The core requires only Python. No Kubernetes cluster, container runtime, AI account, API key, subscription or GPU is needed to practise in simulation mode.

## Quick start

Prerequisite: Python 3.10 or later. Git is needed to clone the repository; downloading the source ZIP is an alternative.

```sh
git clone https://github.com/Akshat-kay/CKA_Mock_drill.git
cd CKA_Mock_drill
python -m kubedrill list
python -m kubedrill start CKA-TRB-001
python -m kubedrill shell
```

On Windows, `py -3` can be used in place of `python`. No package installation is required when running from source.

The `kubedrill>` prompt accepts a supported subset of kubectl commands, for example:

```text
kubedrill> kubectl get pods,svc -A --show-labels
kubedrill> kubectl -n payments describe svc checkout
kubedrill> kubectl -n payments get endpointslice
kubedrill> kubectl -n payments exec probe -- wget -T 5 -O- http://checkout.payments.svc.cluster.local:8080
```

The exercise starts in a deliberately broken state. Inspect the resources, apply a fix and verify the result. Enter `submit` to receive a criterion-by-criterion score. Enter `hint` for assistance or `exit` to resume later.

```sh
python -m kubedrill solution
python -m kubedrill progress
python -m kubedrill recommend
python -m kubedrill dashboard --output progress.html
```

Solutions are available after submission. The dashboard opens locally in a browser. Session data is stored in `~/.kubedrill`; the `KUBEDRILL_HOME` environment variable overrides this location.

Optional package installation: `python -m pip install .` (build dependencies may require downloads).

## Scenario catalog

| ID | Topic | Difficulty | Suggested minutes | Points |
|---|---|---|---:|---:|
| CKA-TRB-001 | Service recovery | Intermediate | 12 | 30 |
| CKA-ARC-001 | RBAC and least privilege | Beginner | 8 | 25 |
| CKA-NET-001 | Cross-namespace NetworkPolicy | Advanced | 15 | 20 |
| CKA-WRK-001 | Scaling and resource requests | Beginner | 8 | 15 |
| CKA-STO-001 | Persistent volume binding | Intermediate | 8 | 10 |

The initial catalog samples all five [CKA curriculum domains](https://github.com/cncf/curriculum/tree/main/cka). These are original exercises, not official or recalled examination questions. This preview does not cover every exam competency.

## Practice modes

- **Individual drills:** inspect and repair simulated resources; receive partial credit for completed requirements.
- **Mini mock:** five tasks, 51 suggested minutes, 100 practice points.
- **Incident practice:** `start CKA-NET-001 --incident` adds incident-response framing.
- **Progress:** local attempt history, domain recommendations and a static HTML dashboard.

```sh
python -m kubedrill mock
python -m kubedrill shell
# Enter submit inside the shell, then advance:
python -m kubedrill mock-next
# Repeat shell and mock-next until the sequence is complete.
python -m kubedrill mock-results
```

Elapsed time is recorded, not enforced. Feedback is available between mock tasks.

## Simulation and assessment

The simulator models a limited set of Kubernetes resources and connectivity behavior. It does not run a real cluster or execute host shell commands. Scoring is deterministic: predefined checks evaluate the resulting state and required connectivity evidence. Mutations invalidate earlier connectivity evidence.

The supported command subset includes resource inspection, JSON and merge patches, scaling, modeled RBAC checks and HTTP/DNS tests. Output differs from actual kubectl in some cases; pipelines, arbitrary YAML application, interactive container shells, SSH and node-level tasks are not supported. See [supported commands and limitations](docs/usage.md).

## Optional integrations

### Disposable Kubernetes lab (experimental)

A real-cluster variant of CKA-TRB-001 is available for development and testing. Requirements: Docker, kind and kubectl on Linux, macOS or WSL2. First-time image downloads require network access.

```sh
python -m kubedrill live-start CKA-TRB-001 --confirm-disposable
python -m kubedrill live-grade
python -m kubedrill live-cleanup --confirm
```

Candidate commands must use the dedicated kubeconfig and context printed at setup. The live grader checks actual resource identities, ready endpoints and an HTTP probe. Live integration validation is pending; see [test status](docs/validation.md). NetworkPolicy and node-level exercises are not supported in live mode.

### AI agents and local models

The optional [Agent Skill](skills/kubedrill/SKILL.md) provides examiner and mentor instructions for compatible agents. Chat-only agents can use the same instructions while candidates run the CLI locally. Native client support depends on the agent and has not been verified across all hosts.

An optional local Ollama mentor is available:

```sh
python -m kubedrill mentor --model YOUR_LOCAL_MODEL "Explain Service targetPort"
```

This requires a locally installed model and a local-only Ollama configuration. An experimental read-only MCP stdio adapter exposes drill metadata, briefs and progress. Further details: [agent integrations](docs/agents.md).

## Development

```sh
python -m unittest discover -s tests -v
```

Core CI runs the test suite, package installation and CLI smoke test on Python 3.10, 3.12 and 3.13. See [validation](docs/validation.md), [architecture](docs/architecture.md), [scenario authoring](docs/scenario-authoring.md) and [roadmap](docs/roadmap.md).

Original CKA-aligned scenarios, simulator improvements and bug reports are welcome. See [contribution guidelines](CONTRIBUTING.md) and [security](SECURITY.md).

## License

[Apache-2.0](LICENSE). Developed with AI assistance. Independent project; not affiliated with CNCF or the Linux Foundation. KubeDrill is supplementary preparation and does not guarantee exam results.
