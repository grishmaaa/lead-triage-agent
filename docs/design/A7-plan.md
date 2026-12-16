# A7 — Implementation Plan

Status: APPROVED 2026-12-17 (Grishma). Built from A1–A6.
Design budget: spent (2 days). Implementation starts on this plan's approval —
which is this document plus Grishma's sign-off.

## Planning assumptions

- Capacity: 4 focused hours/day × 5 days/week (~20 h/week). Correct this if
  the real schedule changes; the estimates below are planning numbers.
- Every task traces to an artifact section or it is cut.
- A milestone completes only when its completion condition is **observable**.

## Milestones

| M | Deliverable | Completion condition | Est. |
|---|-------------|----------------------|------|
| **M0 Baseline** | Repo restructure; pyproject (ruff, mypy strict, pytest); Makefile (`make check`, `make eval`); CI = `make check` + fixture eval only (no local-inference dependency); `.env.example`; **hardware verification:** benchmark the actual quantized GGUF + offload config and verify constrained decoding on the installed llama-server (A-P1) | Clean install → `make check` green in CI; A-P1 answered with measurements, not guesses | 1 day |
| **M1 Typed Core** | Pydantic models (A4 Seam 1); Input Validator + Policy Validator; Evidence Validator; **Policy Evaluator (Grishma types)**; all five failure paths (A5 §5) incl. the missing-assessment normalization; fixture-replay harness — **authored fixtures and recorded cassettes kept distinct** (they prove different things); first golden samples hand-labelled | Deterministic pipeline passes fixture eval **with no LLM present**; escalation, completeness, and failure-path checks tested | 3–4 days |
| **M2 Live Pipeline** | LLM boundary + adapters (verified config from M0 integrated here); Extraction Unit; Semantic Criterion Assessor (batched, A5 §2 contract); Budget Guard; live eval mode; full golden-set run; three-layer + end-to-end results (R2) | `make eval --live` produces a committed report; cost/latency measured; claim-gating wording ready (F1) | 4–5 days |
| **M3 Demonstration + Packaging** | CLI; README (mermaid diagram, backend-switch table, claim-gated eval numbers with counts + limitations); **Docker packaging (v0.2 deliverable)**; seven-item demo package (A6); recorded walkthrough | A stranger reproduces from the README alone; `docker run … eval --fixtures` works with no GPU; README claims cite committed eval numbers only | 2–3 days |

Total: 10–13 working days ≈ 2–2.5 weeks at the planning capacity.

## Docker decision (D8 — revised into v0.2)

Docker is a v0.2 deliverable, not deferred: reproducibility and ease of
evaluation are part of engineering quality, not future deployment features.

- Two execution modes:
  - **Fixture mode** — no GPU, no model server: `docker run lead-triage eval --fixtures`
  - **Live mode** — external model endpoint via `.env`: `docker run --env-file .env lead-triage run /data/lead.json`
- Model weights are **not** bundled in the image.
- Image built and smoke-tested in CI; **CI runs the fixture eval inside the
  built image** (assistant refinement — stronger than host-only).
- **Slim base image** (`python:3.12-slim`, no build bloat) (assistant refinement).
- CLI remains the primary interface; FastAPI is **not** reinstated.
- Optional GPU-enabled inference container: v0.3 candidate.

## Learning split (final)

| Work | Split |
|------|-------|
| Policy Evaluator | **LEARNING — Grishma types it** |
| Evaluation metric computations | **LEARNING — Grishma types them** |
| Eval runner scaffolding | ASSIST |
| Test cases | AI generates; Grishma reviews every test line by line |
| Pydantic schemas / data contracts | Grishma types (initial pass) |
| Provider adapters, logging infra, CI config, CLI + Docker boilerplate, README formatting | ASSIST — Grishma inspects and must explain every line |
| Debugging | Grishma investigates; assistant assists |

Rule: even ASSIST code must be explainable in a technical interview.

## Standing rules

- Failure paths are tested in M1 fixtures — not discovered in M2.
- Each milestone ends green: tests + typecheck + lint + docs, same commit.
- Implementation forcing a change to an approved A1–A6 decision stops and
  returns to design (DESIGN.md).
- No Docker, no FastAPI, no agent loop creeping in before their milestones.

## v0.3 candidates (recorded, not forgotten)

- Docker GPU-enabled inference container; hosted interactive endpoint.
- Agent loop + critic (single-model-echo risk, A3 §residual).
- Precision acceptance threshold once the cost of false-qualified leads is
  quantified (F1).
- Golden-set growth beyond 30–40 samples; practitioner review (A-P3).
- LeadForge tabular scoring feature (parked dataset decision).
