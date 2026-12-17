# KubeDrill

**Practise Kubernetes. Break things safely. Learn to fix them.**

KubeDrill is a local-first, independent practice assistant for the Certified Kubernetes Administrator (CKA) exam. It combines a deterministic offline practice terminal, original scenario-as-code exercises, partial-credit assessment, and an optional portable AI mentor. You do not need ChatGPT Plus, an AI account, an API key, or a GPU to use the core.

> **v0.1.0 preview:** Five curated simulated drills, one experimental live kind lab, and a small read-only MCP interface. No affiliation with CNCF or the Linux Foundation. No exam dumps or actual exam questions. This is a supplementary trainer, not a complete CKA curriculum or a pass guarantee.

## Quick start (free, offline, no pip install)

Requires Python 3.10+ and a copy of this repository. Open a terminal at the repository root:

```sh
python -m kubedrill list
python -m kubedrill start CKA-TRB-001
python -m kubedrill shell
```

Inside the simulated prompt, enter actual-looking kubectl commands. For example:

```text
kubedrill> kubectl get pods,svc -A --show-labels
kubedrill> kubectl -n payments describe svc checkout
kubedrill> kubectl -n payments exec probe -- wget -T 5 -O- http://checkout.payments.svc.cluster.local:8080
```

Investigate, patch, verify, then type `submit`. The simulator is intentionally bounded; it is not a shell or Kubernetes implementation. It cannot reach any real cluster. `describe` returns structured JSON rather than kubectl's exact formatting; `-o yaml` returns JSON (valid YAML 1.2). Shell operators, pipelines, `edit`, arbitrary apply, SSH, and node-level commands are not modeled. Unsupported commands are rejected, not fabricated. See [supported syntax](docs/usage.md).

```sh
python -m kubedrill solution         # after submission
python -m kubedrill progress
python -m kubedrill recommend
python -m kubedrill dashboard --output progress.html
```

Open `progress.html` in a browser. The dashboard is a static local HTML report, with no backend or network dependencies. The default state folder is `~/.kubedrill`; set `KUBEDRILL_HOME` to isolate users or sessions. State files are plain JSON, single-user, single-process oriented, not a tamper-proof examination system. Do not commit them.

Optional installation (may require build dependencies on first install): `python -m pip install .`. Running directly from source is the zero-dependency path. On Windows, use `py -3 -m kubedrill` if `python` is not available. Live labs are intended for Linux/macOS or WSL2 with Docker.

## What can I practise?

| ID | Domain | Difficulty | Minutes | Practice points | Backend |
|---|---|---|---:|---:|---|
| CKA-TRB-001 | Troubleshooting | Intermediate | 12 | 30 | Simulated; live experimental |
| CKA-ARC-001 | Architecture / RBAC | Beginner | 8 | 25 | Simulated |
| CKA-NET-001 | Services & networking | Advanced | 15 | 20 | Simulated |
| CKA-WRK-001 | Workloads & scheduling | Beginner | 8 | 15 | Simulated |
| CKA-STO-001 | Storage | Intermediate | 8 | 10 | Simulated |

The point split follows the published [CKA curriculum](https://github.com/cncf/curriculum/tree/main/cka) (30/25/20/15/10). These five drills sample the domains; they do not cover every objective. Check the [official CKA page](https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/) before your exam. KubeDrill does not assume an exam Kubernetes minor version.

### Mini mock and incident practice

```sh
python -m kubedrill mock             # 5 tasks, 51 suggested minutes, 100 points
python -m kubedrill shell            # complete one task and submit
python -m kubedrill mock-next        # repeat shell + mock-next until complete
python -m kubedrill mock-results
```

The mini mock is a practice sequence, not a full 120-minute simulation. It records elapsed time but does not enforce a countdown, and feedback is available after each task. `start CKA-NET-001 --incident` adds an incident-response framing to the same drill; it is not a separate incident engine. `recommend` chooses an unattempted or weakest domain using local scores; it does not yet generate new executable drills.

## Real Kubernetes (optional, experimental)

Install [Docker](https://docs.docker.com/get-docker/), [kind](https://kind.sigs.k8s.io/docs/user/quick-start/) and [kubectl](https://kubernetes.io/docs/tasks/tools/). Use a disposable lab on a personal machine, never on employer infrastructure. Initial image downloads require network access; afterwards availability depends on local image caches. Docker Engine is free/open source; Docker Desktop licensing can vary by organization.

```sh
python -m kubedrill live-start CKA-TRB-001 --confirm-disposable
# Copy the explicit kubeconfig/context prefix printed by live-start.
# Troubleshoot using real kubectl with that prefix; never use current-context.
python -m kubedrill live-grade
python -m kubedrill live-cleanup --confirm
```

The live runner generates an isolated kind cluster and kubeconfig; it does not import the default kubeconfig. Grading uses actual Service configuration, ready EndpointSlices, resource identities, and HTTP via the probe Pod. Live grading runs its own probe; unlike simulation, it cannot prove the learner personally ran the test. The live runner has not been executed in the authoring environment; see [validation](docs/validation.md). NetworkPolicy and kubeadm labs need separate validated environments and are not enabled for live mode. No pinned kind node image yet; kind uses its installed default. The workload image tags are fixed, but not digest-pinned.

## Bring your own AI (optional)

The [portable Agent Skill](skills/kubedrill/SKILL.md) works as a structured instruction package. An agent can act as an examiner or mentor, generate original conceptual scenarios and review evidence; generated exercises are not deterministic executable drills unless contributed and tested. The local CLI remains the source of truth for curated drills. Copy the skill folder to a compatible host's skill directory or ask your agent to read `skills/kubedrill/SKILL.md` and `AGENTS.md`. Native skill discovery differs by client; see [integration guide](docs/agents.md).

- Codex, Claude Code, GitHub Copilot, Cursor, Gemini CLI: intended skill/manual-instructions compatibility, not end-to-end tested.
- ChatGPT free or any chat agent: paste the skill instructions when native skill upload is unavailable; CLI runs independently on your machine. Do not assume free plans provide shell execution or MCP.
- Ollama: optional local-only mentor endpoint. Install Ollama, download a suitable model, disable cloud features in Ollama, then run `python -m kubedrill mentor --model YOUR_LOCAL_MODEL 'Explain Service targetPort'`. No API keys required. Local model availability and hardware are the user's responsibility.
- MCP: `python -m kubedrill mcp` starts an experimental read-only legacy stdio server exposing scenario metadata, briefs, and local progress. No arbitrary execution tools. The protocol adapter has basic local tests, not host interoperability certification.

## Architecture

```mermaid
flowchart TD
    U[Candidate] --> CLI[Local Python CLI]
    A[Optional AI agent] --> SK[Portable SKILL.md]
    SK --> CLI
    A --> MCP[Read-only MCP adapter]
    MCP --> S[Scenario catalog / progress]
    CLI --> E[Deterministic simulation]
    CLI --> L[Isolated kind runner]
    E --> G[Assessment]
    L --> G
    G --> S
    S --> D[Static HTML dashboard]
```

No model controls the grader. Curated scenario initial state and assessment rules live in JSON, with regression tests for reference solutions and failure cases. The optional mentor does not receive session state, logs, or scores automatically. See [architecture](docs/architecture.md), [authoring](docs/scenario-authoring.md), and [roadmap](docs/roadmap.md).

## Contribute

Run `python -m unittest discover -s tests -v`. Add an original CKA-aligned scenario and deterministic assessment checks; read [CONTRIBUTING.md](CONTRIBUTING.md). The initial loader supports only the existing modeled resources and evaluator types; adding a new failure mechanism may require extending the engine and tests. Never submit actual exam material, employer data, secrets, or destructive production commands.

Apache-2.0. See [LICENSE](LICENSE) and [SECURITY.md](SECURITY.md). This project was developed with AI assistance; maintainers are responsible for reviewing and testing changes before release.

Private release preparation: [GitHub handoff checklist](docs/publishing.md).
