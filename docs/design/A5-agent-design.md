# A5 — Agent Design

Status: RESOLVED 2026-12-17.
Process: assistant drafted → ChatGPT reviewed separately → Grishma decided
(E1–E4, failure-path distinction). See DESIGN.md.

## Scope: v0.2 is a pipeline, not a loop

Two model call sites, finite pipeline, **zero agent-loop iterations**.
Loop/critic/revision are v0.3 candidates (single-model echo, A3 residual risk,
is one reason not to add them now). A bounded retry is a repeated call under
budget control — it is **not** an autonomous agent loop; the distinction is
explicit by design.

## 1. Model-call inventory (exactly two call sites)

| # | Call site | Input | Output |
|---|-----------|-------|--------|
| M1 | Extraction Unit | Untrusted conversation (bounded) + campaign context | `ExtractedFacts` (constrained output) |
| M2 | Semantic Criterion Assessor | Validated criteria definitions + validated facts + evidence spans + bounded excerpts (see §3) | `CriterionAssessment[]` — ONE batched call for all semantic criteria |

No other model call sites exist in v0.2. The Recommendation Composer is
rule-based; the Policy Evaluator is deterministic.

## 2. Semantic assessment contract

```python
class CriterionAssessment(BaseModel):
    criterion_id: str
    status: Literal["met", "not_met", "unknown", "contradictory"]
    evidence_refs: list[str]   # ids of validated ExtractedFacts supplied to M2
    note: str | None           # short rationale; never logged raw (A4 D7)
```

Strict status definitions:

| Status | Meaning |
|--------|---------|
| `met` | Evidence **affirmatively supports** the criterion |
| `not_met` | Evidence **affirmatively establishes** the criterion is not satisfied |
| `unknown` | Insufficient evidence to determine satisfaction |
| `contradictory` | Available evidence contains materially conflicting information |

The critical distinction: **a lead not mentioning their budget is `unknown`,
not `not_met`.** Absence of evidence is not evidence of absence.

- Applicability (`not_applicable`) is determined by campaign **policy**, never
  by the LLM; it is not an assessment status.
- A legitimate `unknown` **may** carry evidence refs (evidence examined but
  insufficient/ambiguous). A legitimate unknown is not malformed output.
- Downgrade rule: `met`/`not_met` with zero evidence refs → `unknown`
  (no evidence, no claim — enforced by code).

## 3. What the assessor may see (E1, resolved)

- Validated extracted facts and their validated evidence spans.
- Bounded excerpts around relevant evidence. Every excerpt carries verified
  source provenance: message ID, timestamp, exact source location.
- **Definitions** of the applicable semantic criteria — never the campaign's
  qualification thresholds or aggregation weights (those belong to the Policy
  Evaluator; the assessor must not be anchored by them).
- Never the full conversation.
- Provenance-verified ≠ trustworthy: excerpt **contents remain untrusted**.

## 4. Evidence reference integrity (enforced by code)

- Every ref resolves to an existing `ExtractedFact` supplied to M2.
- Every referenced fact has ≥1 validated source span.
- `contradictory` references ≥2 conflicting facts.
- The assessor cannot introduce new facts through its rationale.

## 5. Assessment completeness + failure paths

The completeness check is a responsibility of the Policy Evaluator's input
gate (A4 unit 7) — **not** a twelfth component (C4).

Per M2 execution: exactly one assessment per applicable semantic criterion;
no duplicate criterion IDs; no unknown criterion IDs; no silently omitted
criteria.

Failure-path distinction (Grishma, 2026-12-17):

| Situation | Behaviour |
|-----------|-----------|
| Valid assessment returns `unknown` | Accept; apply escalation policy |
| Valid assessment returns `contradictory` | Accept; force `needs_review` |
| Missing criterion assessment | Retry; then deterministic normalization into an explicit `unknown` entry, clearly marked **system-generated missing-assessment**, forcing human review — or fail. Never silently omitted |
| Malformed JSON / invalid schema | Retry; then `invalid_model_output`, verdict null |
| Invalid evidence references | Retry; then reject the invalid output, verdict null |

**Principle: a missing business fact is uncertainty; a broken model contract
is a system failure. They must never become indistinguishable.** Malformed or
structurally invalid outputs are never normalized into successful results.

## 6. Policy mapping (E4, resolved)

- Declarative, versioned rules inside `CampaignPolicy` — no arbitrary Python
  expressions, no executable policy code.
- **Decision table, not weighted scoring**, in v0.2 (no concrete business
  requirement for weights yet):

| Critical criteria | Result |
|-------------------|--------|
| Any `contradictory` | `needs_review` |
| Any `unknown` | `needs_review` |
| Any `not_met` | `not_qualified` |
| All `met` | `qualified` |

Optional criteria have explicitly defined per-campaign handling.

- **System invariants the campaign policy cannot override:**
  - `contradictory` → always `needs_review`
  - critical `unknown` → `needs_review`
  - invalid assessment → never treated as `met`
  - missing assessment → never silently treated as `met`

## 7. Budgets (Budget Guard, every attempt accounted)

| Parameter | Decision | Status |
|-----------|----------|--------|
| Extraction attempts | max 3 | firm |
| Assessment attempts | max 3 | firm |
| Total model calls per run | max 6 (**includes retries**) | firm |
| M2 batching | one batch, all semantic criteria | firm |
| Retry feedback | bounded validation errors only | firm |
| Retry accounting | every attempt consumes budget | firm |
| Agent-loop iterations | zero | firm |
| Per-call timeout | firm structure | number provisional — M1 |
| Input/output token caps per call site | bounded | provisional — M1 (after GGUF benchmark) |
| Total cost cap | `budget_exhausted` when hit | structure firm; initial target $0.02/run (A2 R-NF3), revised only with evidence |

## 8. Failure outcomes

Outcome enum (A2, revised — see DESIGN.md C3): `ok`, `invalid_input`,
`invalid_campaign_config`, `needs_config_review`, `needs_campaign_config`,
`provider_error`, `invalid_model_output`, `budget_exhausted`.

- Provider unavailable after retries → `provider_error`.
- Schema violation after retries → `invalid_model_output`.
- Any `outcome != ok` → `verdict = null`. No failure ever produces a
  fabricated business verdict.

## 9. Termination policy

v0.2 is finite by construction: every run ends in a result or a failure
outcome. Loop-termination policy (max iterations, no-progress detection) is
documented here for v0.3 and deliberately not implemented.

## 10. Prompt versioning

`prompts/extraction_v1.md`, `prompts/semantic_assessment_v1.md` — versioned
files; `prompt_version` recorded in every `TriageResult`; the golden set is
re-runnable against any prompt version (A-P3: regression instrument).

## 11. Critic

None in v0.2. Single-model echo accepted as residual risk (A3). Critic
diversity is a v0.3 decision.

## Constraints flowing into A6

**Test the layers independently with reference inputs** *(revised 2026-12-17,
DESIGN.md R2 — failures can cascade, so "attributable to exactly one layer"
was too strong; the report identifies all observed failures and their
propagation)*:

1. Extraction correctness — facts + spans vs labelled facts
2. Semantic assessment correctness — the assessor receives **reference
   facts** (not the extraction model's output); assessments vs labelled
   per-criterion expectations
3. Policy evaluation correctness — reference assessments fed to the
   deterministic evaluator; verdict vs expected decision-table outcome
   (fixture replay, no model)
4. End-to-end — actual model outputs through the whole pipeline

## M1 provisional items (owners: Grishma)

- Constrained-decoding verification on installed `llama-server` (A-P1).
- GGUF + offload benchmark; confirm or replace the local default model.
- Token caps, per-call timeouts, cost numbers — set from measurements.
