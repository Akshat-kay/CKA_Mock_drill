# Simulator syntax and semantics

`python -m kubedrill shell` accepts one command per line. `python -m kubedrill run 'kubectl ...'` accepts a quoted single command. Use the interactive shell to avoid host-shell quoting errors, particularly on Windows. Commands are tokenized with shlex, never executed. The default namespace is `default`; use `-n` or `-A`. `k` is an alias. The simulator is deliberately not kubectl: no real API, asynchronous controllers, actual Linux processes, file I/O, shell pipelines, redirection, interactive container shell or arbitrary apply. `get -o wide` and default output both use a simplified table.

Supported resources: Pod, Service, EndpointSlice, NetworkPolicy, Namespace, Deployment, Role, RoleBinding, ServiceAccount, PV, PVC. Aliases such as `svc`, `po`, `deploy`, `netpol` are recognized.

- `kubectl get pods,svc -A --show-labels`
- `kubectl -n payments get svc checkout -o yaml` (JSON output, YAML-compatible)
- `kubectl -n payments describe svc checkout` (structured JSON)
- `kubectl -n payments get endpointslice -l kubernetes.io/service-name=checkout`
- `kubectl -n payments patch svc checkout --type=merge -p '<JSON object>'`
- `kubectl -n payments patch svc checkout --type=json -p '<JSON patch array>'`
- Service also supports a narrow default strategic merge on selector and one port keyed by service port. General strategic merge is not implemented.
- `kubectl -n jobs scale deployment worker --replicas=3`
- `kubectl -n payments exec probe -- curl --max-time 5 http://HOST:PORT`
- `kubectl -n payments exec probe -- wget -T 5 -O- http://HOST:PORT`
- `kubectl -n payments exec probe -- nslookup HOST`
- `kubectl auth can-i list pods --as=system:serviceaccount:ops:reporter -n ops`

Only HTTP is modeled; flags are accepted for typical curl/wget forms but not fully emulated. Connectivity requires the correct Service or Pod destination, modeled listener port and ingress policy. For grading, use the exact FQDN specified in the brief and the direct Pod IPs when requested. Successful/denied tests are credited only at the current state revision; any patch invalidates previous test evidence. A timeout in the networking model represents an ingress policy denial, not a general real-cluster diagnosis. Actual Kubernetes networking can behave differently. RBAC checks model the supplied Role and binding only; storage models Gi sizes, matching access modes and class. Deployment grading checks desired spec, not readiness. `submit` freezes a session and records partial credit. `solution` displays example commands after submitting; alternate valid supported patches are accepted. `hint` increments the local hint counter. `start --replace` explicitly discards an unfinished drill. Time is recorded, not enforced. Use one process per KUBEDRILL_HOME to avoid conflicting writes.
