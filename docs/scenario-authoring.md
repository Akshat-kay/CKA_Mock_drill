# Scenario as code

Copy an existing JSON file in `kubedrill/scenarios`. Keep a unique ID, a primary CKA domain, title, difficulty, positive minutes and points, a candidate-facing brief without spoilers, resource objects, checks, reference solution and hint. `live` must be false unless a real runner explicitly supports it. Do not copy real exam questions.

Example check:

```json
{"label":"Service port preserved","points":5,"resource":"Service","name":"checkout","namespace":"payments","path":"spec.ports.0.port","equals":8080}
```

Check variants include `probe` (namespace/source/target/port/allowed, optional direct IPs), `auth` (existing RBAC drill only), and `binding` (existing storage drill only). Engine has fixed assumptions for certain drills, including role names and Pod IPs. New variants require changes to engine/tests. The current mini mock selects exactly one task per domain; before adding a sixth drill, update mock selection and curriculum tests to keep 100 points. Each initial state must be below full score and a tested supported reference solution must achieve full score. Include negative tests that reject incomplete fixes, excessive access and stale verification. Do not assume CNI enforcement or readiness from manifests alone. Live exercises require integration tests with a healthy baseline, injected failure, successful remediation, negative tests, cleanup, and exact supported versions.
