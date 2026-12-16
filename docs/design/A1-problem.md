# A1 — Problem & Scope Spec

Status: resolved 2026-12-16 (Grishma + assistant + ChatGPT; see DESIGN.md).

## Problem statement

Sales teams receive leads with incomplete, unstructured, or contradictory
information across conversations and campaign data. The agent converts this
information into a structured, evidence-backed triage result: who the lead is,
how qualified they are, what is missing, and what to do next.

The salesperson remains responsible for the final decision. The agent is
decision support, not an autonomous sales representative.

## Target user

A salesperson or small sales team who manually reads lead conversations and
campaign data to decide where to spend time. Today this is slow, inconsistent,
and untraceable.

## Reference scenario

A lead arrives from a campaign with a chat history in which the prospect
mentions a budget, contradicts an earlier timeline, and leaves the company
name out. The agent produces: extracted facts with source citations, a
qualification verdict against the campaign's criteria, an explicit list of
missing fields and contradictions, and a recommended next action. The
salesperson sees *why* the agent decided what it decided without trusting an
unsupported model judgment.

## Success (observable)

Given a valid lead with campaign configuration, the agent returns a
structured result — verdict, evidence citations, missing/contradiction
flags, and next action — within the latency and cost targets in A2, on at
least 80% of a hand-labelled golden set, with 100% of cited spans present in
the source.

## Non-goals (v0.2)

- Not an autonomous sales rep: no outreach to leads, no CRM writes.
- No duplicate-lead detection (same person across campaigns is out of scope).
- No multilingual conversations: English-only; non-English input returns a
  defined outcome (`invalid_input`, reason `unsupported_language`), never a
  silent guess.
- No production-scale claims: 80% agreement is a demo acceptance threshold.
- No real lead PII sent to cloud APIs in demos (local-first inference).

## Constraints

- Time: ~2 weeks total; design budget 2 days (15%), tracked in DESIGN.md.
- Money: local inference (llama.cpp, $0 API spend); cloud only for synthetic
  demos. Local cost ≈ electricity + hardware wear, external spend $0.
- Skill gaps: Grishma is fast at theory, slow at sustained implementation —
  milestones are tagged LEARNING/ASSIST in the plan (A7).
- LLM backend: OpenAI-compatible client only; local default, cloud switchable
  via `.env`. Never vendor-locked to one provider.
