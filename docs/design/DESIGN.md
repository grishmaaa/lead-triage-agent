# DESIGN.md — lead-triage-agent design log

Method: `ship-portfolio-project` skill (7-artifact method).
Design budget: 2 days of the ~2-week v0.2 hardening (15%). When exhausted,
undecided items become provisional assumptions with owners and building starts.

## Conversation log

| Stage | Questions covered | Agents used | Decision reached | Disagreement & resolution | Provisional assumptions (owner) | Artifact section |
|-------|-------------------|-------------|------------------|---------------------------|----------------------------------|------------------|
| A1+A2 | Problem boundary, campaign fallback, escalation mechanism, targets, ground truth, invalid input, injection, freshness, duplicates, privacy, language, verdict states | Assistant + ChatGPT (separate sessions, compared 2026-12-16) | Full resolution recorded in A1 and A2 | 4 disagreements logged below, all resolved | A-P1 latency (Grishma, validated in M1) | A1, A2 |
| A3 | Threat model: frame, trust boundaries, attack surfaces, assumptions | Grishma framed → assistant structured → ChatGPT reviewed separately; compared 2026-12-16 | Full resolution recorded in A3 | D5, D6 logged below, both resolved by Grishma | A-P1..A-P3 (Grishma, validation conditions in A3) | A3 |
| A4 | Architecture: components, four seams, technology decisions, logging policy | Assistant drafted → ChatGPT reviewed separately → Grishma decided; compared 2026-12-16 | Full resolution recorded in A4 | D7 logged below; R1 refinement; consistency correction (outcome retained) | M1 verification items (Grishma): constrained decoding + GGUF benchmark | A4 |
| A5 | Agent design: call inventory, semantic assessment contract, budgets, failure paths | Assistant drafted → ChatGPT reviewed separately → Grishma decided; compared 2026-12-17 | Full resolution recorded in A5 | C3, C4, C5 logged below; E1–E4 resolved | M1 provisional items (Grishma): token caps, timeouts, cost numbers | A5 |
| A6 | Verification & eval: frame, golden set, modes/cadence, layer tests, metrics, claims | Grishma framed → assistant drafted → ChatGPT reviewed → Grishma confirmed F1–F4 as a package; compared 2026-12-17 | Full resolution recorded in A6 | Zero disagreements this round; R2 refinement + A6-P1..P3 revisions logged | A6-P1..P3 (Grishma, revisions in A6) | A6 |
| A7 | Implementation plan: milestones, learning split, Docker packaging, timeline | ChatGPT proposed starting position → assistant reviewed → Grishma refined (Docker) → approved 2026-12-17 | Full resolution recorded in A7 | D8 logged below; two assistant refinements accepted (slim image, CI fixture eval inside built image) | Planning capacity assumption (Grishma, correct if schedule changes) | A7 |

## Disagreements that changed a decision

| # | Topic | Assistant position | ChatGPT position | Resolution (owner: Grishma) |
|---|-------|--------------------|------------------|------------------------------|
| D1 | Campaign criteria fallback | Chain: campaign → generic → refuse | Conditional: never silently substitute generic; contradictory config → `needs_config_review` | **ChatGPT won.** Its version cannot produce a confident-but-wrong qualification from a bad config. |
| D2 | Escalation trigger | Rule-based (mandatory field w/o evidence, contradiction, ambiguity) | Same | **Agreement.** Model self-reported confidence is not the deciding mechanism. |
| D3 | State model | (raised during comparison) Run outcomes and lead verdicts must be separate fields | Single status list mixing both | **Assistant won.** `outcome` (run-level) and `verdict` (lead-level) are two fields; a run returning an outcome error is not an eval accuracy data point. |
| D4 | Cloud cost target vs local-first | Flagged contradiction: $0.02/run cloud target but no PII to cloud in demos | Proposed $0.02 cloud target | **Both.** Target kept, scoped explicitly: applies to synthetic-data runs only (A2 R-NF3). |
| D7 | PII in local logs | Assistant: allow + document (logs never leave the machine) | ChatGPT: redact by default even locally (logs escape via git, screenshots, backups) | **ChatGPT won.** Redact by default, allowlist-based logging (A4 Seam 4). Personal values + conversation text never in ordinary logs; debugging = explicit temporary access to source. |
| D8 | Docker packaging | ChatGPT's initial A7 position: defer to v0.3 candidate | Grishma challenged ("wouldn't that be easier for project checkers?") → ChatGPT revised: Docker is a v0.2 deliverable (fixture mode needs no GPU; weights not bundled) | **Grishma's challenge won, revision accepted** with two assistant refinements: slim base image; CI runs fixture eval inside the built image (A7 D8). Recorded as a decision, not silent drift. |

## Refinements to earlier decisions

| ID | Refines | Change | Source |
|----|---------|--------|--------|
| R1 | A1/A2 "recency-aware" contradiction rule | Newer does not automatically win: an explicit correction supersedes; a merely different value is an unresolved contradiction → escalate. Both pieces of evidence preserved | ChatGPT A4 review, accepted by Grishma |
| R2 | A5 "wrong verdict attributable to exactly one layer" | Failures can cascade. Layers tested independently with **reference inputs** (assessor gets reference facts, not extraction output); report identifies all observed failures + propagation. A5 constraints section patched | ChatGPT A6 review, accepted by Grishma |

## Consistency corrections

| ID | Correction | Resolution |
|----|------------|------------|
| C1 | ChatGPT proposed renaming `outcome` → `run_status` in A4 | **Rename rejected.** `outcome` stays as frozen in A2 D3 to prevent A2↔A4 drift. Substance accepted: `verdict` nullable when `outcome != ok`; `policy_version` recorded on every result (A4 Seam 1) |
| C2 | Component count inconsistency (9 vs 10 vs 11) | Final inventory: 10 pipeline/support units + cross-cutting Budget Guard = 11 (A4 Part A) |
| C3 | `invalid_model_output` needed in A5 but A2's outcome enum was frozen | **Enum explicitly extended** (A2 revision 2026-12-17) rather than silently drifting. `provider_error` = unavailable after retries; `invalid_model_output` = schema violation after retries. Any `outcome != ok` → `verdict = null` |
| C4 | ChatGPT's A5 flow inserted an "Assessment Validator" between M2 and the Policy Evaluator | **Not a twelfth unit** — it is a responsibility of A4 unit 7 (Policy Evaluator input gate): completeness, status validity, evidence-ref integrity. Inventory stays at 11 |
| C5 | Failure-path conflation: "invalid → retry → unknown/review" mixed system failures with business uncertainty | **Grishma's distinction (2026-12-17), recorded in A5 §5:** valid `unknown`/`contradictory` → accept + escalate; missing assessment → retry, then system-generated `unknown` marker forcing review (or fail); malformed output → `invalid_model_output`, verdict null; invalid refs → reject, verdict null. Principle: a missing business fact is uncertainty; a broken model contract is a system failure — never indistinguishable |

## Architectural constraints carried into A4 (from A3)

1. Extraction and qualification are separate components; a deterministic
   evaluator applies campaign policy wherever expressible.
2. Semantic criteria: model-evaluated with evidence, subject to review —
   never silently resolved.
3. The LLM never modifies trusted policy from untrusted content.

## Constraints carried into A6 (from A5)

**Test the layers independently with reference inputs** *(revised per R2 —
failures can cascade; "exactly one layer" replaced; see A5 and A6)*:

1. Extraction correctness — facts + spans vs labelled facts
2. Semantic assessment correctness — assessor receives reference facts, not
   extraction output; assessments vs labelled per-criterion expectations
3. Policy evaluation correctness — reference assessments → deterministic
   evaluator → expected verdict (fixture replay, no model)
4. End-to-end — actual model outputs through the whole pipeline

## M0 verification notes & status (2026-12-17)

### A-P1 constrained-decoding verification — DONE (partial)

Tested against the live local llama-server (`http://127.0.0.1:8080/v1`,
model `qwen4-35b-a3b`), 2026-12-17:

- `response_format: {"type": "json_schema", ...}` is **accepted** by the
  installed server; with an adequate token budget the output is valid,
  schema-conforming JSON (`finish_reason: stop`, enum-respecting values).
- **Finding 1 — reasoning-token overhead:** the model is a reasoning model.
  A 43-token prompt consumed **839 completion tokens** (mostly
  `reasoning_content`) before emitting ~60 tokens of actual JSON.
  Consequence: A5 §7 token budgets, the $0.02/run target (A2 R-NF3), and
  cassette sizes must account for reasoning overhead. Provisional numbers
  stay provisional until measured properly in M0 step 7.
- **Finding 2 — latency risk:** the same call ran well beyond 60 s at
  max_tokens=2000. The P95 ≤ 60 s target (R-NF1 / A-P1) may need revision —
  per the claim-gating rule (F1), no README numbers until measured.

### M0 status — NOT STARTED (next session begins here)

Planned steps (agreed 2026-12-17, ASSIST milestone — Grishma inspects and
must explain every line; she types none):

0. Persist these findings — **DONE** (this section).
1. Inventory v0.1 repo contents (read-only).
2. `pyproject.toml`: metadata, deps, dev deps, `[tool.ruff]`, `[tool.mypy]`
   strict. Replaces requirements.txt.
3. `Makefile`: `make check` = ruff → mypy → pytest; `make eval` placeholder
   until M1 fixture eval.
4. CI rework: `make check` only; no live-eval job (hosted runners cannot
   reach the local llama-server — F3 constraint).
5. `.env.example` update for the LLM boundary (A4 Seam 2).
6. Make v0.1 code pass the new gates: print()→logging, bare excepts,
   annotations. Mechanical only; behavior unchanged; tests stay green.
7. Hardware verification (remaining): inspect llama-server launch flags /
   offload config; measure reasoning-token overhead + latency on a
   representative extraction-shaped call; feed A5 §7 budgets.
8. One green commit: tests + typecheck + lint + docs, pushed.

M0 completion condition: clean install → `make check` green in CI; A-P1
answered with measurements.

## Resolutions (A6, 2026-12-17 — confirmed by Grishma as a package)

| ID | Decision | Resolution |
|----|----------|------------|
| F1 | Metrics and claims | Report actual metrics with counts + limitations; gate README/LinkedIn *claims* on measured results; no invented precision floor yet |
| F2 | Dataset sourcing | `DeepMostInnovations/saas-sales-conversations` (Apache-2.0) accepted with provenance requirements (A6): pinned revision, sample IDs, corruption log, attribution retained, automatic labels never ground truth |
| F3 | Eval cadence | Fixtures every push (CI); live smoke after prompt/model changes (local); full golden at milestones; holdout at release |
| F4 | Demo interface | CLI-only v0.2 + seven-item demo package (A6); hosted endpoint deferred to v0.3; architecture not compromised for a demo URL |

## Constraints carried into A7

- CI runs `make check` and fixture evaluation only — no dependency on the
  locally hosted inference server (hosted runners cannot reach it).
- Live/full/holdout evaluations are local commands Grishma runs at the
  cadence in F3; milestone acceptance includes the applicable eval results.

## Open items carried forward

| ID | Item | Owner | Validation condition |
|----|------|-------|----------------------|
| A-P1 | P95 latency ≤ 60 s is unverified on local hardware; grounding pipeline is multi-call | Grishma | Measured in M1 on Grishma's machine; README claims only measured numbers |
| A-P2 | 80% agreement is a demo acceptance threshold, not a production claim | Grishma | Revisit after golden-set labeling; report precision/recall alongside |
| A-P3 | "Reference labels", not objective ground truth, until a sales practitioner reviews rubric + ambiguous examples | Grishma | Practitioner review available or not; noted as limitation in README |
