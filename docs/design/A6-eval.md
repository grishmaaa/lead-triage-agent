# A6 — Verification & Eval

Status: RESOLVED 2026-12-17.
Process: Grishma framed → assistant drafted → ChatGPT reviewed separately →
Grishma confirmed F1–F4 as a package. See DESIGN.md.

## Frame (Grishma)

"It works" must be provable three ways — none replaces another:

| Evidence | What it proves |
|----------|----------------|
| Green CI | Code, schemas, contracts and deterministic logic pass tests |
| Evaluation report | The model performs against human-labelled examples |
| Live demo | The complete pipeline works end to end |

**A system works when its behaviour is reproducible, its outputs meet
predefined acceptance criteria, and its failures are observable and
explainable.** A green CI does not prove the model understands sales
qualification; an eval does not prove the pipeline runs; a demo proves
neither alone.

The engineering loop this artifact implements: **define expected behaviour →
run the system → compare actual against expected → classify failures → fix →
rerun → measure regression.**

## Golden set

- **Source (F2, logged):** conversations sampled from
  `DeepMostInnovations/saas-sales-conversations` (Apache-2.0). Dataset card
  verified 2026-12-17: 100k synthetic GPT-4-generated conversations,
  *automatic* outcome/engagement annotations, single training split.
- **Provenance requirements:** pin the dataset revision; record sample IDs
  and every corruption modification; keep originals and modified variants
  traceable; retain attribution and licence metadata.
- **Labels:** hand-applied by Grishma against the campaign rubric. The
  dataset's automatic conversion labels are **never** qualification ground
  truth.
- **Caveat (stated in README):** synthetic SaaS coverage, not proof of
  performance on real sales conversations.
- **Size and status:** 30–40 curated samples = evaluation + regression set,
  **not** a generalization benchmark (A6-P1).
- **Leakage rule:** corrupted variants of the same source conversation must
  never straddle dev and holdout.
- **Holdout:** run only at release checkpoints; prompt tuning cannot leak
  into it.

### Sample format (JSONL in git, frozen)

```json
{
  "id": "g017",
  "source": { "dataset_rev": "...", "sample_id": "...", "corruption": "none | injected | incomplete | stale | adversarial" },
  "holdout": false,
  "input": { "lead": {}, "campaign_policy_ref": "campaign_x@v2" },
  "expected": {
    "verdict": "not_qualified",
    "criteria": { "budget": "unknown", "timeline": "met" },
    "flags": ["contradiction:timeline"]
  },
  "labels_by": "grishma",
  "label_date": "2026-12-__"
}
```

## Modes and cadence (F3)

| Evaluation | Cadence | Runs where |
|------------|---------|------------|
| Unit + fixture replay | Every push | CI (`make check` + fixture eval) |
| Live smoke (3–5 samples) | After prompt/model changes | Local (llama-server) |
| Full golden-set evaluation | Milestone checkpoints | Local |
| Holdout evaluation | Release checkpoints | Local |

**CI constraint (binding for A7):** CI runs `make check` and fixture
evaluation only. No dependency on the locally hosted inference server.

## Fixture-replay mode

- **Cassettes:** recorded model responses keyed by (model revision, prompt
  version, schema version, inference configuration). Any change re-records
  (A6-P2).
- **Separation:** cassettes test deterministic pipeline behaviour; golden
  labels evaluate correctness. They are never mixed.
- **What it proves:** schema validation, escalation rules, completeness
  checks, decision-table aggregation, output shape, and all five failure
  paths of A5 §5 — the machinery, not the intelligence.

## Live mode and layer tests (R2)

Failures can **cascade**: a wrong extraction can flow through a correct
assessment and a correct evaluation. Each layer is therefore tested
**independently, with reference inputs**:

| Layer | How it is tested |
|-------|------------------|
| Extraction | Extracted facts vs manually labelled facts |
| Semantic assessment | The assessor receives **reference facts** (not the extraction model's output) → assessments vs human per-criterion labels |
| Policy evaluation | Reference criterion assessments fed into the deterministic evaluator → expected verdict verified |
| End-to-end | Actual model outputs through the whole pipeline |

The report identifies **all observed failures and their propagation** — a
sample may contain more than one.

## Metrics (always with denominators; counts reported with percentages)

- Agreement: overall + per-criterion (x/N).
- Precision and recall for `qualified`, with counts. The primary fear
  (poor-quality qualified leads) is a **precision** problem: precision
  answers "can I trust a lead the agent calls qualified?"
- Contradiction detection: precision **and** recall of the flags, not just
  a count.
- Citation integrity: exact-span existence (target 100%) reported
  **separately** from semantic evidence correctness (D5).
- Cost per run; p95 latency with observed sample count; cold-start
  distinguished from warm runs.

## Regression gate

Compare against frozen expected outputs; a regression blocks the milestone
(A4). `make eval` is the command.

## Claim gating (F1)

- README/LinkedIn claims are **conditional on measured results**, with exact
  numbers, sample counts and limitations:
  - Good: "87.5% precision (7/8) on 40 curated synthetic examples."
  - Bad: "Production-ready lead qualification with 87.5% accuracy."
- No invented precision floor yet; a real acceptance threshold comes when
  the cost of false-qualified leads is quantified.
- Reports committed: `evals/report.json` + human-readable summary. README
  cites committed numbers only.

## Demo package (F4 — v0.2 is CLI-only)

1. Reproducible installation command.
2. Sample synthetic lead input.
3. Successful qualification output.
4. Insufficient-information example.
5. Contradictory-evidence example.
6. Short recorded walkthrough.
7. Link to the repository and green CI pipeline.

Hosted interactive endpoint: v0.3 candidate. The architecture is not
compromised for a demo URL.

## Assumptions (revised per review; all provisional)

- **A6-P1:** 30–40 samples are an initial regression suite, useful for
  regression testing — not evidence of generalization or real-world
  qualification quality. *Owner: Grishma; revisit if the project grows.*
- **A6-P2:** Cassettes remain valid only for the exact (model revision,
  prompt version, schema version, inference configuration) they were
  recorded under. *Owner: Grishma; enforced by keying.*
- **A6-P3:** Double-labelling measures self-consistency, not objective
  correctness. *Owner: Grishma; limitation stated per S3/D6.*
