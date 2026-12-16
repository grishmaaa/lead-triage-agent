# A4 — Architecture

Status: RESOLVED 2026-12-16.
Process: assistant drafted → ChatGPT reviewed separately → Grishma decided
(D7, consistency correction) → revisions incorporated. See DESIGN.md.

## Architecture constraints (binding)

1. Extraction and qualification are separate components (A3).
2. **The Policy Evaluator is deterministic and never delegates the final
   verdict to an LLM.** Semantic assessments are inputs to it, not its decision.
3. The LLM never modifies trusted policy from untrusted content.
4. The Semantic Criterion Assessor receives trusted criteria + validated
   evidence and can never alter the campaign policy.
5. Logging is allowlist-based: only explicitly approved metadata is logged;
   raw conversation text and evidence spans are not logged by default (D7).

## Part A — Responsibility units (11: 10 pipeline/support + 1 cross-cutting)

| # | Unit | Responsibility |
|---|------|----------------|
| 1 | Input Validator | Validates lead payload + request structure; emits `invalid_input` outcomes |
| 2 | Policy Store | Loads and versions the trusted campaign policy; the evaluator's only source |
| 3 | Policy Validator | Validates policy schema + configuration consistency; emits `invalid_campaign_config` / `needs_config_review` / `needs_campaign_config`. Campaign config riding in a lead payload does not auto-become trusted |
| 4 | Extraction Unit | One LLM call (constrained output): untrusted conversation → structured facts + evidence spans. Extracts only; decides nothing |
| 5 | Evidence Validator | Deterministic checks: cited spans exist verbatim; message IDs and timestamps valid; conflicting values in structured fields compared. Semantic contradiction interpretation belongs to the assessor/human, not here |
| 6 | Semantic Criterion Assessor | Assesses criteria not expressible as deterministic rules; returns status + evidence refs per the A5 contract. Cannot modify policy |
| 7 | Policy Evaluator | Deterministic: evaluates deterministic criteria, consumes semantic assessments, aggregates verdict via campaign decision rules, fires escalation (A2 R7). Owns the verdict |
| 8 | Recommendation Composer | Rule-based next action from verdict + missing fields + predefined action mappings. No LLM call |
| 9 | Eval Harness | Two modes — fixture replay (no inference; validates aggregation/escalation/output logic) and live evaluation (real model; measures extraction quality, semantic assessment, cost, latency). Passing fixtures ≠ model quality |
| 10 | Run Logger | Allowlist logging (see Seam 4) |
| 11 | Budget Guard (cross-cutting) | Caps on **every** model call: max input/output tokens, retries, calls per run, timeouts, total cost → `budget_exhausted` |

**No agent loop in v0.2.** Extraction → validate → assess → evaluate is a
finite pipeline. Loop/critic/revision is a v0.3 candidate (single-model-echo
risk, A3, is one reason not to add it now).

## Pipeline flow

```mermaid
flowchart LR
    L[lead.json] --> IV[1 Input Validator]
    IV -->|outcome error| O[TriageResult: outcome]
    IV --> EU[4 Extraction Unit] --> EV[5 Evidence Validator]
    PS[(2 Policy Store)] --> PV[3 Policy Validator]
    PV -->|validated policy| PE[7 Policy Evaluator]
    EU --> SCA[6 Semantic Criterion Assessor]
    EV --> SCA
    SCA -->|assessments| PE
    PE --> RC[8 Recommendation Composer] --> R[TriageResult: verdict]
    BG[11 Budget Guard] -.caps every LLM call.-> EU & SCA
    EH[9 Eval Harness] --> IV
    LOG[10 Run Logger] -.events.-> EU & EV & SCA & PE
```

## Part B — Retrofit-expensive seams

### Seam 1 — Data model (Pydantic v2, all versioned)

- `LeadRecord` — input payload.
- `CampaignPolicy` — trusted, versioned, schema-validated (criteria: id,
  type deterministic|semantic, expression/thresholds, decision-rule weights).
- `ExtractedFacts` — field → {value, span(s), source message id, timestamp}.
- `TriageResult`:
  - `outcome` (name frozen in A2 D3; the `run_status` rename was rejected to
    prevent A2↔A4 drift): `ok` | `invalid_input` | `invalid_campaign_config` |
    `needs_config_review` | `needs_campaign_config` | `provider_error` |
    `budget_exhausted`
  - `verdict` — **nullable; null whenever `outcome != ok`**. `qualified` |
    `not_qualified` | `needs_review`
  - facts, evidence citations, missing fields, contradictions, per-criterion
    assessments, recommendation
  - `policy_version`, `schema_version`, `prompt_version`, model id +
    inference backend info (reproducibility record)
- `GoldenSample` — input + reference labels (verdict, per-criterion
  expectations, flags) + holdout flag.

### Seam 2 — LLM boundary

- Single interface: `complete(ModelRequest) -> ModelResult` carrying
  constrained-output request (grammar/JSON-schema), finish reason, token usage.
- Adapters: llama.cpp local (default) + OpenAI-compatible cloud; switched via
  `.env` only. Provider compatibility does **not** guarantee identical
  constrained-output behaviour — both paths revalidate output regardless.
- **Cloud adapter hard-blocks real data** (T7): synthetic runs only.
- Prompts are versioned files; every run logs prompt version + model id.

### Seam 3 — Eval harness

- `evals/golden/*.jsonl` frozen in git; git is the versioning system.
- `make eval`: fixture-replay mode (offline, no model) + live mode
  (llama-server).
- Metrics: agreement overall + **per-criterion**, precision/recall for
  `qualified`, citation integrity = 100%, contradiction detection, cost/run,
  p95 latency. Holdout separate. Regression blocks the milestone.

### Seam 4 — Logging (allowlist, D7)

- **Allowlist approach:** log only explicitly approved metadata — field names,
  stage, timestamps, durations, model id, token counts, validation results,
  verdict path, all version fields.
- **Redacted by default, even locally:** personal values (names, emails,
  phones) and conversation text / evidence spans never enter ordinary logs.
  Local is not risk-free: logs escape via git, screenshots, backups, shared
  debugging.
- Debugging original source data: explicit, temporary, never ordinary logs.
- Cloud requests: synthetic data only.

## Part C — Technology decisions (ADR-lite)

| Choice | Decision | Rejected alternative |
|--------|----------|----------------------|
| Validation/config | Pydantic v2 | hand-rolled dicts (v0.1) |
| Framework | No LangChain — explicit seams | LangChain hides the A3/A4 boundaries |
| Retrieval | None in v0.2 | vector DB (no requirement yet) |
| Golden set | JSONL in git | SQLite/Postgres (30–40 rows) |
| Tooling | pytest, ruff, mypy strict; `make check` + `make eval` | — |
| Interface | CLI primary (`python -m triage run <lead.json>`); **`server.py` removed in v0.2** (check dependents; git retains history) | FastAPI-first (no client needs HTTP yet) |
| Recommendations | Rule-based templates | LLM-phrased next actions (extra call, untestable prose) |

## Backend-switch table (README)

| | Local (dev default) | Cloud (demo) |
|---|---|---|
| `LLM_BASE_URL` | `http://127.0.0.1:8080/v1` | provider URL |
| `LLM_MODEL` | `qwen4-35b-a3b` | provider model |
| Data | real leads OK | synthetic only (hard block) |
| Code changes | none | none — `.env` only |

## M1 verification items (from A-P1 + review)

1. Confirm constrained decoding (grammar / JSON schema) on the installed
   `llama-server` build. Fallback: schema validation + bounded retry (2
   attempts, error fed back), then defined failure — output never reaches
   qualification.
2. Benchmark the actual quantized GGUF + offload configuration on Grishma's
   machine; memory footprint ≠ active-parameter count. Confirm or replace the
   local default before it is declared in the README.

## Open items → A5

- **Semantic assessment contract** (A5 owns it): what makes a criterion
  supported; unsupported vs unknown; contradictory representation; required
  evidence per assessment; how the Policy Evaluator consumes assessments;
  call/token budget for assessment.
- Critic diversity (A5).
- What the Semantic Criterion Assessor is allowed to see (raw history vs
  validated facts + spans) — A5 decision.
